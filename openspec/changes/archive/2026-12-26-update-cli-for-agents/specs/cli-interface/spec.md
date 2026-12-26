## ADDED Requirements

### Requirement: Self-Sufficient Help

The CLI help SHALL be enough to use the tool without other documentation, and everything it states SHALL match the behaviour.

#### Scenario: Help content

- **WHEN** user runs `alice-pdf --help` or `-h`
- **THEN** the help is on stdout with exit code 0
- **AND** it covers purpose, first steps, engine choice and cost, options, output, limits, exit codes, requirements and examples

### Requirement: Output Channels

The CLI SHALL write only results to stdout, and progress, warnings and errors to stderr.

#### Scenario: JSON output

- **WHEN** `--json` is used
- **THEN** stdout holds one valid JSON object, also when no table is found
- **AND** each file reused from a previous run is marked as such

### Requirement: Exit Codes

The CLI SHALL exit with 0 on success, 1 on runtime errors and 2 on invalid usage, with a stable message prefix.

#### Scenario: No tables

- **WHEN** all pages are processed and no table is found
- **THEN** the exit code is 0

#### Scenario: Failed pages

- **WHEN** at least one page fails
- **THEN** the exit code is 1 and the failed pages are listed

#### Scenario: Invalid value

- **WHEN** an argument is missing, unknown or not valid, such as `--pages 0`
- **THEN** the exit code is 2, before any extraction or network call

### Requirement: Explicit Paid Engines

The CLI SHALL use an engine that calls a paid API only when `--engine` asks for it.

#### Scenario: API key in the environment

- **WHEN** `MISTRAL_API_KEY` is set and `--engine` is not given
- **THEN** Camelot is used and nothing is sent over the network

### Requirement: Limited Deletions

The CLI SHALL delete only output files of the PDF being processed.

#### Scenario: Other files in the output folder

- **WHEN** `--no-resume` is used in a folder with other CSV files
- **THEN** those files are left untouched
