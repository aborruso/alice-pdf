## ADDED Requirements

### Requirement: Camelot Row Joining

The system SHALL keep the rows found by Camelot as they are, unless `--camelot-join-rows` is given.

#### Scenario: Default

- **WHEN** a row has only 1 or 2 filled cells
- **THEN** it is written as a row of its own

#### Scenario: Joining on request

- **WHEN** `--camelot-join-rows` is used
- **THEN** each row with only 1 or 2 filled cells is joined to the next one
- **AND** a warning says how many rows were joined
