## ADDED Requirements

### Requirement: Tagged Engine Selection

The CLI SHALL offer `--engine tagged` and SHALL use it only when explicitly requested.

#### Scenario: Explicit selection

- **WHEN** user runs `alice-pdf input.pdf output/ --engine tagged`
- **THEN** tables are read from the PDF structure tree

#### Scenario: Not selected automatically

- **WHEN** user runs `alice-pdf` on a tagged PDF without `--engine`
- **THEN** the engine is chosen as before

#### Scenario: Incompatible options

- **WHEN** user combines `--engine tagged` with an option specific to another engine
- **THEN** the CLI exits with an error naming the option

### Requirement: Tagged Tables Hint

The CLI SHALL suggest `--engine tagged` when another engine is used on a PDF with tagged tables, without changing the engine.

#### Scenario: PDF with tagged tables

- **WHEN** another engine is used on a PDF whose structure tree has a table with rows
- **THEN** a message suggesting `--engine tagged` is logged before extraction
- **AND** extraction continues with the chosen engine

#### Scenario: Check not possible

- **WHEN** the structure tree cannot be read
- **THEN** no message is logged and extraction continues
