# Change: Add tagged engine (tables from the PDF structure tree)

## Why

Tagged PDFs already declare rows and cells in their structure tree (`Table` > `TR` > `TH`/`TD`), but every current engine infers them from lines, text positions or images. On the PDF of issue #1 this costs wrong values: 98.3% exact rows with pdfplumber, 20.5% with camelot.

## What Changes

- Add `tagged` to `--engine`, never selected automatically
- Add `alice_pdf/tagged_extractor.py`, built on pdfplumber/pdfminer.six (no new dependency)
- Write one CSV per logical table (`{stem}_table{n}.csv`), with a `page` column per row
- Other engines log a hint, before extracting, when the PDF has tagged tables
- Fail with a clear error on untagged PDFs and on tagged PDFs without tables

## Impact

- Affected specs: `cli-interface`, `extraction-workflow`
- Affected code: `alice_pdf/cli.py`, `alice_pdf/tagged_extractor.py` (new), `tests/`
- Docs: `README.md`, `docs/best-practices.md`, `CLAUDE.md`, `LOG.md`
- Existing engines: same output, one more log line on PDFs with tagged tables
