## 1. Test files
- [x] 1.1 LibreOffice PDF: `TH`, `RowSpan`/`ColSpan`, two tables on one page → verify: `pdfinfo -struct-text` shows them
- [x] 1.2 Typst PDF: same table with `THead`/`TBody` → verify: as above
- [x] 1.3 Custom tag names through `RoleMap`, and rows with a different number of cells → verify: as above
- [x] 1.4 Table across two pages; tagged PDF without tables; untagged PDF
- [x] 1.5 Commit the sources used to generate them

## 2. Engine
- [x] 2.1 Failing tests for every case above → verify: red
- [x] 2.2 `alice_pdf/tagged_extractor.py` → verify: tests green
- [x] 2.3 Wire into `cli.py`: choices, routing, help → verify: CLI tests green

## 3. Checks
- [x] 3.1 MUR PDF: 2690 data rows plus header, 4 columns plus `page`, same cells as the prototype
- [x] 3.2 Full test suite green, other engines untouched

## 4. Docs
- [x] 4.1 `README.md`, `docs/best-practices.md`, `CLAUDE.md`, `LOG.md`, including the split-row limitation

## 5. Hint from the other engines
- [x] 5.1 `has_tagged_tables()` and log line in `cli.py` → verify: tests, and time on the MUR PDF
