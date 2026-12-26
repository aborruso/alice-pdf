## ADDED Requirements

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
