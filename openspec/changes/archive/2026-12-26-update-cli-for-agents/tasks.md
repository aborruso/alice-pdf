## 1. Behaviour
- [x] 1.1 Failing tests for each row of the table in `proposal.md`, no network → verify: red
- [x] 1.2 Validation, exit codes, stderr, prefixes → verify: green
- [x] 1.3 Failed pages and written files returned by the extractors; `--json` → verify: stdout parsed as JSON in every outcome
- [x] 1.4 Engine choice and `--no-resume` → verify: a CSV of the user survives with all engines

## 2. Help
- [x] 2.1 Rewrite `--help` → verify: a test checks that every option and exit code is listed
- [x] 2.2 Run every free example as written; paid ones only up to the network call

## 3. Acceptance
- [x] 3.1 A new agent with only the command name and a task, no code or docs → verify: right at the first try
- [x] 3.2 Fix the help or the CLI and repeat with another new agent until it is

## 4. Close
- [x] 4.1 Full suite, docs, `LOG.md`
