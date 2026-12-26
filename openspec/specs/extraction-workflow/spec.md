# extraction-workflow Specification

## Purpose
TBD - created by archiving change update-camelot-scan-block. Update Purpose after archive.
## Requirements
### Requirement: Camelot Scan Guard
The system SHALL detect image-only (scanned) PDFs before invoking Camelot and abort Camelot extraction with a clear error.

#### Scenario: Scanned PDF blocked
- **WHEN** the user selects `--engine camelot` for a PDF whose selected pages have no extractable text
- **THEN** the tool SHALL stop before extraction
- **AND** exit with a non-zero status and an error message that Camelot cannot process scanned PDFs
- **AND** suggest using a different engine (e.g., `textract` or `mistral`).

#### Scenario: Native PDF allowed
- **WHEN** the user selects `--engine camelot` for a PDF whose selected pages contain extractable text
- **THEN** Camelot extraction proceeds as today (respecting flavor, merge, resume options).

### Requirement: Engine Routing

The system SHALL route to the correct extraction engine based on `--engine` parameter including Camelot.

#### Scenario: Camelot engine routing

- **WHEN** `--engine camelot`
- **THEN** `camelot_extractor.extract_tables_with_camelot()` is called with flavor parameter

### Requirement: Common Parameters

The system SHALL pass common parameters to both extraction engines.

#### Scenario: Common parameters passed

- **WHEN** un motore viene invocato
- **THEN** riceve parametri comuni: `pdf_path`, `output_dir`, `pages`, `dpi`, `merge_output`, `resume`

### Requirement: Textract-Specific Behavior

The system SHALL handle Textract-specific behavior correctly.

#### Scenario: No schema/prompt support

- **WHEN** viene usato Textract
- **THEN** non viene generato prompt da schema (Textract estrae tabelle senza prompt strutturato)

#### Scenario: Textract API timeout

- **WHEN** Textract API supera il timeout
- **THEN** la pagina viene saltata con warning (no retry automatico come Mistral)

### Requirement: Camelot Extraction

The system SHALL extract tables from PDF using Camelot library.

#### Scenario: Lattice mode extraction

- **WHEN** Camelot is invoked with `flavor='lattice'`
- **THEN** tables are detected using border lines
- **AND** output CSV files are created per table per page

#### Scenario: Stream mode extraction

- **WHEN** Camelot is invoked with `flavor='stream'`
- **THEN** tables are detected using whitespace/alignment
- **AND** output CSV files are created per table per page

### Requirement: Camelot Page Processing

The system SHALL process PDF pages with Camelot using common parameters.

#### Scenario: Page selection

- **WHEN** pages parameter is provided (e.g., "1-3,5")
- **THEN** only specified pages are processed with Camelot

#### Scenario: Merge output

- **WHEN** merge_output is True
- **THEN** all Camelot-extracted tables are merged into single CSV with page column

### Requirement: Camelot Error Handling

The system SHALL handle Camelot-specific errors gracefully.

#### Scenario: No tables found

- **WHEN** Camelot finds no tables on a page
- **THEN** page is logged with warning and skipped
- **AND** processing continues with next page

#### Scenario: PDF parsing error

- **WHEN** Camelot fails to parse a page
- **THEN** error is logged with page number
- **AND** page is added to failed_pages list
- **AND** processing continues with next page

### Requirement: Tagged Table Extraction

The system SHALL extract tables from the structure tree of tagged PDFs, resolving custom tag names through `RoleMap`.

#### Scenario: Table spanning several pages

- **WHEN** one tagged table spans several pages
- **THEN** a single CSV named `{stem}_table{n}.csv` is written
- **AND** each row has the page of its content in the `page` column

#### Scenario: Empty and merged cells

- **WHEN** a table has empty cells, `RowSpan` or `ColSpan`
- **THEN** every value stays in its own column
- **AND** the value of a merged cell is repeated in all the cells it covers

#### Scenario: Header cells

- **WHEN** a table starts with rows made only of `TH` cells
- **THEN** those rows become the column names

#### Scenario: Rows of different length

- **WHEN** rows have a different number of cells
- **THEN** shorter rows are padded with empty cells and a warning is logged

### Requirement: Tagged Engine Common Options

The system SHALL support `--pages` and `--merge` with the tagged engine, and SHALL always reprocess the PDF.

#### Scenario: Page selection

- **WHEN** `--pages` excludes the page holding the table header
- **THEN** only rows of the selected pages are written
- **AND** the column names are still those of the header

#### Scenario: Merge output

- **WHEN** `--merge` is used
- **THEN** all tables are also written to `{stem}_merged.csv`

#### Scenario: Previous output

- **WHEN** CSV files from a previous run exist
- **THEN** the tables are extracted again and the files replaced

### Requirement: Tagged Engine Errors

The system SHALL stop with a clear error when there is no tagged table, without falling back to another engine.

#### Scenario: No tagged tables

- **WHEN** the PDF is untagged, or is tagged but has no tables
- **THEN** the CLI exits with a non-zero status
- **AND** the error says which case applies and suggests `--engine pdfplumber`

### Requirement: Camelot Row Joining

The system SHALL keep the rows found by Camelot as they are, unless `--camelot-join-rows` is given.

#### Scenario: Default

- **WHEN** a row has only 1 or 2 filled cells
- **THEN** it is written as a row of its own

#### Scenario: Joining on request

- **WHEN** `--camelot-join-rows` is used
- **THEN** each row with only 1 or 2 filled cells is joined to the next one
- **AND** a warning says how many rows were joined

### Requirement: Tagged Column Check

The system SHALL compare the column declared by the tags with the position of the text, and SHALL report the cells that do not match without changing the output.

#### Scenario: Wrong tags

- **WHEN** the text of a cell is drawn inside the borders of another column
- **THEN** a warning gives page, row, declared column, actual column and text
- **AND** `--json` lists it in `misplaced_cells`
- **AND** the CSV holds the value where the tags put it, and the exit code is 0

#### Scenario: Check not possible

- **WHEN** the vertical borders of a row do not match its cells
- **THEN** nothing is reported as misplaced for that row
- **AND** its page is listed in `unchecked_pages`

