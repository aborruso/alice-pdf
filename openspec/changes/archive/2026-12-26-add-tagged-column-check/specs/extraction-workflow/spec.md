## ADDED Requirements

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
