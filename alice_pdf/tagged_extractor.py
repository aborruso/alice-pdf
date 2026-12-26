#!/usr/bin/env python3
"""
Extract tables from the structure tree of tagged PDFs.

A tagged PDF declares its tables (Table > TR > TH/TD), so rows and cells are read, not inferred.
"""

import glob
import logging
import re
from collections import defaultdict
from pathlib import Path

import pandas as pd
import pdfplumber
from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfparser import PDFParser
from pdfminer.pdftypes import resolve1
from pdfminer.psparser import literal_name

from .camelot_extractor import _parse_page_numbers, _selected_pages, make_unique_columns

logger = logging.getLogger(__name__)


def _join_chars(chars):
    """Join characters, adding a space where a line break is the only separator."""
    text = ""
    previous = None
    for char in chars:
        if (
            previous
            and abs(char["top"] - previous["top"]) > 0.7 * max(char["size"], previous["size"])
            and not previous["text"].endswith("-")
        ):
            text += " "
        text += char["text"]
        previous = char
    return text


class _StructureTree:
    """The raw structure tree of a PDF, with the text of its marked content.

    pdfplumber's own structure tree is not used: it drops empty cells, and with them the column
    position.
    """

    def __init__(self, document):
        self.root = resolve1(document.catalog.get("StructTreeRoot"))
        self.role_map = resolve1(self.root.get("RoleMap")) or {} if self.root else {}
        self.page_numbers = {}
        self.chars = {}

    def load_text(self, pdf):
        """Read the characters of all pages: the slow part, not needed to look for tables."""
        self.page_numbers = {page.page_obj.pageid: page.page_number for page in pdf.pages}
        # MCIDs are unique per page, not per document
        self.chars = defaultdict(list)
        for page in pdf.pages:
            for char in page.chars:
                self.chars[page.page_number, char.get("mcid")].append(char)
            page.close()

    def tag(self, node):
        """Return the standard tag name, following the RoleMap."""
        if not isinstance(node, dict) or "S" not in node:
            return None
        name = literal_name(resolve1(node["S"]))
        seen = set()
        while name in self.role_map and name not in seen:
            seen.add(name)
            name = literal_name(resolve1(self.role_map[name]))
        return name

    def page(self, node, inherited):
        return self.page_numbers.get(getattr(node.get("Pg"), "objid", None), inherited)

    def children(self, node):
        kids = resolve1(node.get("K"))
        if kids is None:
            return []
        return [resolve1(kid) for kid in (kids if isinstance(kids, list) else [kids])]

    def find(self, node, wanted, page=None):
        """Yield (node, page) for the elements with a wanted tag, without entering nested tables."""
        for kid in self.children(node):
            if not isinstance(kid, dict):
                continue
            kid_page = self.page(kid, page)
            tag = self.tag(kid)
            if tag in wanted:
                yield kid, kid_page
            elif tag != "Table":
                yield from self.find(kid, wanted, kid_page)

    def tables(self, node, page=None):
        """Yield (table, page) in document order, nested tables included."""
        for kid in self.children(node):
            if isinstance(kid, dict):
                kid_page = self.page(kid, page)
                if self.tag(kid) == "Table":
                    yield kid, kid_page
                yield from self.tables(kid, kid_page)

    def content(self, node, page):
        """Yield (page, chars) for each piece of content of a cell, nested tables excluded."""
        if isinstance(node, int):  # bare MCID
            yield page, self.chars.get((page, node), [])
        elif isinstance(node, dict) and self.tag(node) != "Table":
            page = self.page(node, page)
            if "MCID" in node:  # marked-content reference
                yield page, self.chars.get((page, node["MCID"]), [])
            else:
                if self.tag(node) == "P":
                    yield page, None  # paragraph boundary
                for kid in self.children(node):
                    yield from self.content(kid, page)

    def cell(self, node, page):
        """Return the text of a cell and the page where it starts (None if empty)."""
        runs = [[]]
        first_page = last_page = None
        for content_page, chars in self.content(node, page):
            if chars is None:
                runs.append([])
                continue
            if not "".join(c["text"] for c in chars).strip():
                runs[-1].extend(chars)
                continue
            first_page = first_page or content_page
            if content_page != last_page:
                runs.append([])
                last_page = content_page
            runs[-1].extend(chars)
        text = " ".join(_join_chars(run) for run in runs)
        return re.sub(r"\s+", " ", text).strip(), first_page

    def span(self, node, name):
        """Return RowSpan or ColSpan, stored in one attribute object or in an array of them."""
        attributes = resolve1(node.get("A"))
        for item in attributes if isinstance(attributes, list) else [attributes]:
            item = resolve1(item)
            if isinstance(item, dict) and name in item:
                value = resolve1(item[name])
                return min(max(value, 1), 1000) if isinstance(value, int) else 1
        return 1


def _read_table(tree, table, table_page):
    """Return the rows of a table as (page, is_header, values), with merged cells repeated."""
    rows = []
    open_spans = {}  # column -> [rows still covered, value]
    lengths = set()
    last_page = table_page or 1

    for row, row_page in tree.find(table, {"TR"}, table_page):
        values = []
        header = []
        page = None

        def fill_open_spans():
            while len(values) in open_spans:
                span = open_spans[len(values)]
                span[0] -= 1
                if not span[0]:
                    del open_spans[len(values)]
                values.append(span[1])

        for cell, cell_page in tree.find(row, {"TH", "TD"}, row_page):
            fill_open_spans()
            text, text_page = tree.cell(cell, cell_page)
            page = page or text_page
            if text:
                header.append(tree.tag(cell) == "TH")
            row_span = tree.span(cell, "RowSpan")
            for _ in range(tree.span(cell, "ColSpan")):
                if row_span > 1:
                    open_spans[len(values)] = [row_span - 1, text]
                values.append(text)
        fill_open_spans()

        last_page = page or last_page
        lengths.add(len(values))
        rows.append((last_page, bool(header) and all(header), values))

    if len(lengths) > 1:
        logger.warning(f"  Rows with a different number of cells ({sorted(lengths)}): padding the shorter ones")
    width = max(lengths, default=0)
    return [(page, header, values + [""] * (width - len(values))) for page, header, values in rows]


def _to_dataframe(rows):
    """Split header and data, and add the page column."""
    header_rows = 0
    while header_rows < len(rows) and rows[header_rows][1]:
        header_rows += 1
    if header_rows == len(rows):  # every cell is a TH: only the first row can be the header
        header_rows = 1

    if not header_rows:
        # No TH: same rule as the pdfplumber engine
        filled = [sum(1 for value in values if value) for _, _, values in rows]
        if filled[0] and filled[0] >= 0.8 * sum(filled) / len(filled):
            header_rows = 1

    names = []
    for i in range(len(rows[0][2])):
        levels = [values[i] for _, _, values in rows[:header_rows] if values[i]]
        # dict.fromkeys drops the repetitions left by merged header cells
        names.append(" ".join(dict.fromkeys(levels)) or f"col_{i}")

    data = [[page] + values for page, _, values in rows[header_rows:]]
    return pd.DataFrame(data, columns=make_unique_columns(["page"] + names))


def has_tagged_tables(pdf_path):
    """Return True if the structure tree has a table with rows. Never raises: it only drives a hint."""
    try:
        with open(pdf_path, "rb") as f:
            tree = _StructureTree(PDFDocument(PDFParser(f)))
            if not tree.root:
                return False
            return any(next(tree.find(table, {"TR"}), None) for table, _ in tree.tables(tree.root))
    except Exception as e:
        logger.debug(f"Could not look for tagged tables: {e}")
        return False


def extract_tables_with_tagged(pdf_path, output_dir, pages="all", merge_output=False):
    """
    Extract tables from the structure tree of a tagged PDF.

    Writes one CSV per logical table ({stem}_table{n}.csv), replacing those of a previous run.

    Args:
        pdf_path: Path to PDF file
        output_dir: Output directory for CSV files
        pages: Pages whose rows are kept ('all', '1', '1-3', '1,3,5')
        merge_output: If True, merge all tables into single CSV

    Returns:
        Number of tables extracted

    Raises:
        ValueError: the PDF is not tagged, has no tagged tables, or no selected page exists
    """
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    selection = _selected_pages(pdf_path, pages)

    logger.info(f"Processing PDF: {pdf_path}")

    with pdfplumber.open(pdf_path) as pdf:
        tree = _StructureTree(pdf.doc)
        if not tree.root:
            raise ValueError("The PDF is not tagged: it has no structure tree. Try --engine pdfplumber")
        tree.load_text(pdf)
        selected = set(_parse_page_numbers(selection, len(pdf.pages)))
        tables = [_read_table(tree, table, page) for table, page in tree.tables(tree.root)]

    tables = [rows for rows in tables if rows and rows[0][2]]
    if not tables:
        raise ValueError("The PDF is tagged, but its structure tree has no tables. Try --engine pdfplumber")

    # Numbered on the whole document, so that names do not depend on the selected pages
    dataframes = {}
    for n, rows in enumerate(tables):
        df = _to_dataframe(rows)
        if pages != "all":
            df = df[df["page"].isin(selected)]
            if df.empty:
                continue
        dataframes[n] = df

    output_dir.mkdir(parents=True, exist_ok=True)
    own_output = re.compile(re.escape(pdf_path.stem) + r"_table\d+\.csv")
    for previous in output_dir.glob(f"{glob.escape(pdf_path.stem)}_table*.csv"):
        if own_output.fullmatch(previous.name):
            previous.unlink()

    if not dataframes:
        logger.warning(f"No tagged tables on the selected pages ({pages})")

    for n, df in dataframes.items():
        output_file = output_dir / f"{pdf_path.stem}_table{n}.csv"
        df.to_csv(output_file, index=False, encoding="utf-8-sig")
        logger.info(f"  Table {n}: {df.shape}, saved: {output_file}")

    if merge_output and dataframes:
        frames = [
            df.set_axis(make_unique_columns([name.replace(" ", "_") for name in df.columns]), axis=1)
            for df in dataframes.values()
        ]
        merged_df = pd.concat(frames, ignore_index=True)
        merged_file = output_dir / f"{pdf_path.stem}_merged.csv"
        merged_df.to_csv(merged_file, index=False, encoding="utf-8-sig")
        logger.info(f"Merged all tables into: {merged_file} ({merged_df.shape})")

    return len(dataframes)
