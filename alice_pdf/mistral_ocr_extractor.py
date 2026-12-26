#!/usr/bin/env python3
"""
Extract tables from PDF using the current Mistral OCR model (mistral-ocr-latest).
Uses dedicated /v1/ocr endpoint for high-accuracy table extraction.
"""

import logging
from pathlib import Path
import shutil
import re
from io import StringIO

from mistralai.client import Mistral
from mistralai.client.utils.retries import BackoffStrategy, RetryConfig
import pandas as pd

from .extractor import pdf_page_to_base64, natural_sort_key
from .results import ExtractionResult, delete_outputs

logger = logging.getLogger(__name__)


def count_html_header_rows(html_content):
    """
    Count the <tr> rows inside <thead>.

    Mistral OCR emits multi-level headers (colspan/rowspan) as several rows in
    <thead>: passing only the first one to pandas leaves the others in the data.

    Args:
        html_content: HTML string containing table markup

    Returns:
        Number of header rows, 1 when no <thead> is present
    """
    try:
        from lxml import html as lxml_html

        tree = lxml_html.fromstring(html_content)
        return max(1, len(tree.xpath("//thead/tr")))
    except Exception as e:
        logger.debug(f"Could not count header rows, assuming 1: {e}")
        return 1


def flatten_column_names(columns):
    """
    Flatten a pandas MultiIndex of column names into plain strings.

    Levels repeated by rowspan and pandas' "Unnamed: ..." placeholders are
    dropped, so ("Country", "Country") becomes "Country" and
    ("Higher Education", "KA 1") becomes "Higher Education - KA 1".
    """
    flat = []
    for col in columns:
        parts = []
        for level in col:
            level = str(level).strip()
            if not level or level.startswith("Unnamed:") or level in parts:
                continue
            parts.append(level)
        flat.append(" - ".join(parts) if parts else "")
    return flat


def parse_html_table_to_dataframe(html_content):
    """
    Parse HTML table to DataFrame using pandas.

    Args:
        html_content: HTML string containing table markup

    Returns:
        DataFrame with parsed table data, empty DataFrame on failure
    """
    try:
        header_rows = count_html_header_rows(html_content)
        header = list(range(header_rows)) if header_rows > 1 else 0

        # pandas.read_html returns list of DataFrames
        # Use StringIO to avoid FutureWarning about literal HTML
        dfs = pd.read_html(StringIO(html_content), header=header)
        if dfs:
            df = dfs[0]
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = flatten_column_names(df.columns)
            return df
        else:
            logger.warning("No tables found in HTML content")
            return pd.DataFrame()
    except Exception as e:
        logger.error(f"Failed to parse HTML table: {e}")
        logger.debug(f"HTML content: {html_content[:500]}...")
        return pd.DataFrame()


def parse_markdown_table_to_dataframe(markdown_content):
    """
    Parse a markdown table to DataFrame.

    Markdown carries no colspan/rowspan, so a multi-level header arrives as a
    first row with gaps: the empty cells are filled from the value on their
    left, which is what the gaps stand for. Use --table-format html when the
    table has multi-level headers.

    Args:
        markdown_content: markdown string containing a pipe table

    Returns:
        DataFrame with parsed table data, empty DataFrame on failure
    """
    try:
        rows = []
        for line in markdown_content.splitlines():
            line = line.strip()
            if not line.startswith("|"):
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            # Skip the |---|---| separator row
            if all(set(cell) <= set("-: ") and cell for cell in cells):
                continue
            rows.append(cells)

        if not rows:
            logger.warning("No table rows found in markdown content")
            return pd.DataFrame()

        header = []
        last = ""
        for cell in rows[0]:
            # An empty cell continues the span of the header on its left
            last = cell or last
            header.append(last)

        body = rows[1:]
        # A spanned first row (duplicated labels) followed by a row whose first
        # cell is empty means the second row is the lower header level, not data
        spanned = len(set(header)) < len(header)
        if spanned and body and not body[0][0]:
            header = [
                f"{top} - {sub}".strip(" -") if sub else top
                for top, sub in zip(header, body[0])
            ]
            body = body[1:]

        return pd.DataFrame(body, columns=header)
    except Exception as e:
        logger.error(f"Failed to parse markdown table: {e}")
        logger.debug(f"Markdown content: {markdown_content[:500]}...")
        return pd.DataFrame()


def extract_tables_with_mistral_ocr(
    pdf_path,
    output_dir,
    api_key,
    pages="all",
    dpi=150,
    merge_output=False,
    resume=True,
    table_format="html",
    extract_header=False,
    extract_footer=False,
    timeout_ms=60_000,
):
    """
    Extract tables from PDF using Mistral OCR API.

    Args:
        pdf_path: Path to input PDF file
        output_dir: Directory to save output CSV files
        api_key: Mistral API key
        pages: Page range (e.g., "1-3,5" or "all")
        dpi: Resolution for PDF-to-image conversion
        merge_output: Whether to merge all tables into single CSV
        resume: Skip pages that already have output files
        table_format: Output format from API ("html" or "markdown")
        extract_header: Extract page headers
        extract_footer: Extract page footers
        timeout_ms: Initial timeout in milliseconds

    Returns:
        ExtractionResult with the number of tables and the failed pages
    """
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Delete the previous output of this PDF if not resuming
    if not resume:
        delete_outputs(output_dir, pdf_path.stem)

    # Parse page range
    import pymupdf
    doc = pymupdf.open(pdf_path)
    total_pages = len(doc)
    doc.close()

    if pages == "all":
        page_list = list(range(total_pages))
    else:
        page_list = []
        for part in pages.split(","):
            if "-" in part:
                start, end = map(int, part.split("-"))
                page_list.extend(range(start - 1, end))  # Convert to 0-based
            else:
                page_list.append(int(part) - 1)  # Convert to 0-based

    logger.info(f"Processing {len(page_list)} pages from {pdf_path.name}")

    # Track results
    table_count = 0
    failed_pages = []

    # Process each page
    for page_num in page_list:
        # Check if already processed (resume mode)
        existing_files = list(output_dir.glob(f"{pdf_path.stem}_page{page_num + 1}_table*.csv"))
        if existing_files and resume:
            logger.info(f"Page {page_num + 1}: Skipping (already processed, found {len(existing_files)} tables)")
            table_count += len(existing_files)
            continue

        logger.info(f"Page {page_num + 1}: Converting to image (DPI={dpi})")

        # Convert page to base64 image
        try:
            image_base64 = pdf_page_to_base64(pdf_path, page_num, dpi=dpi)
        except Exception as e:
            logger.error(f"  Failed to render page {page_num + 1}: {e}")
            failed_pages.append(page_num + 1)
            continue

        # Call OCR API with progressive timeout retry
        response = None
        max_attempts = 3
        timeout_increments = [timeout_ms, timeout_ms * 2, timeout_ms * 4]

        for attempt in range(max_attempts):
            current_timeout = timeout_increments[attempt]

            try:
                # Create client with current timeout
                backoff = BackoffStrategy(
                    initial_interval=2,
                    max_interval=10,
                    exponent=2,
                    max_elapsed_time=current_timeout // 1000,
                )
                retry_config = RetryConfig(
                    strategy="exponential",
                    backoff=backoff,
                    retry_connection_errors=True,
                )
                client = Mistral(api_key=api_key, timeout_ms=current_timeout, retry_config=retry_config)

                if attempt > 0:
                    logger.info(f"  Retry attempt {attempt}/{max_attempts - 1} with timeout {current_timeout}ms")

                # Call OCR API
                response = client.ocr.process(
                    model="mistral-ocr-latest",
                    document={
                        "type": "image_url",
                        "image_url": f"data:image/png;base64,{image_base64}",
                    },
                    table_format=table_format,
                    extract_header=extract_header,
                    extract_footer=extract_footer,
                )
                break  # Success

            except Exception as e:
                error_str = str(e).lower()
                is_timeout = "timeout" in error_str or "timed out" in error_str
                is_transient = "status 500" in error_str or "status 503" in error_str or "status 429" in error_str
                is_retryable = is_timeout or is_transient

                if is_retryable and attempt < max_attempts - 1:
                    if is_timeout:
                        logger.warning(f"  Request timed out after {current_timeout}ms")
                    else:
                        logger.warning(f"  Transient API error (will retry): {e}")
                    continue
                elif is_retryable:
                    logger.error(f"  All retry attempts failed after {current_timeout}ms")
                    logger.error(f"  Failed to process page {page_num + 1}: {e}")
                    failed_pages.append(page_num + 1)
                    break
                else:
                    # Non-retryable error (auth, etc.)
                    logger.error(f"  Failed to process page {page_num + 1}: {e}")
                    failed_pages.append(page_num + 1)
                    break

        if response is None:
            continue  # Skip to next page

        # Parse OCR response
        page_table_count = 0
        for page_data in response.pages:
            tables = page_data.tables or []

            if not tables:
                logger.info(f"  No tables found on page {page_num + 1}")
                continue

            for table_idx, table_obj in enumerate(tables):
                # Parse HTML or markdown content
                if table_format == "html":
                    df = parse_html_table_to_dataframe(table_obj.content)
                else:
                    df = parse_markdown_table_to_dataframe(table_obj.content)

                if df.empty:
                    logger.info(f"  Table {table_idx}: empty, skipping")
                    continue

                # Insert page column at the beginning
                df.insert(0, "page", page_num + 1)

                # Save CSV
                output_file = output_dir / f"{pdf_path.stem}_page{page_num + 1}_table{table_idx}.csv"
                df.to_csv(output_file, index=False, encoding="utf-8-sig")

                logger.info(f"  Table {table_idx}: {len(df)} rows → {output_file.name}")
                page_table_count += 1
                table_count += 1

        if page_table_count == 0:
            logger.info(f"Page {page_num + 1}: No valid tables extracted")

    # Merge output if requested
    if merge_output:
        csv_files = sorted(output_dir.glob(f"{pdf_path.stem}_page*_table*.csv"), key=natural_sort_key)

        if csv_files:
            logger.info(f"\nMerging {len(csv_files)} CSV files...")

            dfs = []
            for csv_file in csv_files:
                df = pd.read_csv(csv_file)
                # Standardize column names (spaces to underscores)
                df.columns = [col.replace(" ", "_") for col in df.columns]
                dfs.append(df)

            # Concatenate and sort by page
            merged_df = pd.concat(dfs, ignore_index=True)
            merged_df = merged_df.sort_values("page")

            # Save merged file
            merged_file = output_dir / f"{pdf_path.stem}_merged.csv"
            merged_df.to_csv(merged_file, index=False, encoding="utf-8-sig")
            logger.info(f"Merged output: {merged_file.name} ({len(merged_df)} rows)")

    # Summary
    logger.info(f"\n{'='*60}")
    logger.info(f"Extraction complete: {table_count} tables from {len(page_list)} pages")
    if failed_pages:
        logger.warning(f"Failed pages: {failed_pages}")
    logger.info(f"{'='*60}")

    return ExtractionResult(table_count, tuple(failed_pages))
