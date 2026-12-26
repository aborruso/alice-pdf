# Change: Join camelot rows only on request

## Why

Rows with only 1 or 2 filled cells were always joined to the next one, as if they were wrapped text. In tables with few columns this joins real rows: on a 98-page PDF with 4 columns it gives 2503 rows instead of 2625.

## What Changes

- **BREAKING** camelot no longer joins those rows
- Add `--camelot-join-rows` to get the previous behaviour, with a warning

## Impact

- Affected specs: `extraction-workflow`
- Affected code: `alice_pdf/camelot_extractor.py`, `alice_pdf/cli.py`
