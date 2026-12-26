## Context

Issue #1. Its prototype was reproduced on the MUR PDF: 2691 rows, all with 4 cells, about 10 s. On small PDFs exported from LibreOffice and Typst the prototype shifts cells next to a `RowSpan` and joins distinct tables, so both points need explicit handling.

## Goals / Non-Goals

- Goals: output the table as it is tagged, with correct column positions
- Non-Goals: rejoining rows split by a page change; automatic engine choice

## Decisions

- **Read the raw tree of the whole document.** pdfplumber's own structure tree loses empty cells and, page by page, loses rows.
- **Text is looked up by `(page, mcid)`**, because MCIDs are unique only within a page.
- **A line break with no space or hyphen around it becomes a space**, otherwise forced breaks in a cell join two words.
- **A nested table gets its own CSV** and is left out of the cell that holds it.
- **Spans repeat the value** in every covered cell, as `mistral-ocr` already does through `pd.read_html`.
- **Header**: leading rows made only of `TH` cells; several levels are joined into one name. Without them, the pdfplumber rule applies (first row filled at least 80% of the average). Duplicate names get a numeric suffix.
- **Header and spans are resolved on the full table, then `--pages` filters rows**, so column names survive when the header is on an excluded page.
- **Row page**: the page of the first content found in the row; a row with no content takes the page of the previous row.
- **Always reprocess**: resume looks for per-page files, which do not exist here. Previous `{stem}_table{n}.csv` files are replaced, only after a successful extraction.
- **Hint from the other engines**: logged before extraction, so it is useful with paid engines too. It reads only the tree, not the text, and stops at the first table with rows. A failure of this check never stops the extraction.
- **File name** `{stem}_table{n}.csv`, with `n` from 0 as in the other engines and numbered on the whole document, so it does not change with `--pages`.

## Risks / Trade-offs

- Wrong tags give wrong tables → not the default engine; ragged rows are padded and logged with a warning
- Rows split across pages stay split → documented limitation, follow-up
