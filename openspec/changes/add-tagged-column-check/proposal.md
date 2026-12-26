# Change: Warn when tagged cells are in the wrong column

## Why

The `tagged` engine trusts the tags of the PDF. When they are wrong, a value ends up in another column without any warning. The position of the text on the page can reveal it: on two real PDFs, a throwaway test found all the known errors with no false alarm.

## What Changes

- `tagged` compares the declared column of each cell with the vertical borders drawn on the page
- Cells out of place are listed on stderr and in `--json` (`misplaced_cells`), with the declared and the actual column
- Pages where the check was not possible are listed too (`unchecked_pages`)
- The CSVs and the exit code do not change

## Impact

- Affected specs: `extraction-workflow`
- Affected code: `alice_pdf/tagged_extractor.py`, `alice_pdf/results.py`, `alice_pdf/cli.py`
- Not included: moving the cells, joining rows split by a page change
