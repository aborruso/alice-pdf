# Change: Make the CLI usable by an AI agent from its help alone

## Why

An agent should succeed at the first try reading only `alice-pdf --help`. Running the CLI on real and wrong inputs (2026-12-26) shows that today it cannot, and that some failures look like successes:

| Input | Today |
|---|---|
| All pages fail (API error) with `mistral`, `mistral-ocr` | exit 0, "0 tables processed" |
| `--pages 0` with pdfplumber | extracts the last page, saved as `page0` |
| `--pages 99` or `3-1` with pdfplumber | exit 0, 0 tables |
| `--pages foo` | exit 1, `invalid literal for int()` |
| Second engine on the same output folder | silently reuses the CSV of the first engine |
| `--no-resume` with `mistral-ocr` | deletes every CSV in the folder, also those of the user |
| `--no-resume` with the other engines | deletes nothing, while the help says it clears the folder |
| `MISTRAL_API_KEY` set, no `--engine` | switches to a paid API and uploads the PDF |
| Errors and progress | on stdout, with a timestamp |
| Help | says pdfplumber works on scanned PDFs: it does not |

## What Changes

- Rewrite `--help`: purpose, first steps, engine choice, options, output, limits, times, exit codes, requirements, runnable examples
- Add `--json`: stdout holds only one JSON object with engine, pages, failed pages and the list of files with rows, columns and a `reused` flag
- **BREAKING** Progress, warnings and errors go to stderr; stdout holds only the result
- **BREAKING** Exit codes: 0 done (also with no tables), 1 runtime error or any failed page, 2 invalid usage
- **BREAKING** Without `--engine` the engine is always `camelot`: no switch to Mistral because of an environment variable. Mistral-only options without `--engine` are a usage error
- Stable prefixes `alice-pdf: error:` and `alice-pdf: usage error:`, with the fix when known
- Validate PDF path, `--pages`, numbers, schema file and credentials before any extraction or network call
- **BREAKING** `--no-resume` deletes, for every engine, only the files of this PDF (`{stem}_page*_table*.csv`, `{stem}_table*.csv`, `{stem}_merged.csv`)
- Stop deleting `alice_debug.log` and `alice_run.log` from the current folder: nothing writes them

## Impact

- Affected specs: `cli-interface`
- Affected code: `alice_pdf/cli.py`, return value of the six extractors, `tests/`
- Docs: `README.md`, `docs/best-practices.md`, `CLAUDE.md`, `LOG.md`
- Extracted data: unchanged, except that camelot now saves all the tables of a page. Until now it saved only the first one and reported them all
- `mistral` and `textract` redo the most recent page only if it is among the selected ones, and with all its tables
- camelot warns when it joins a row with 1 or 2 filled cells to the next one (existing behaviour, silent until now)
- Next version: 0.3.0
