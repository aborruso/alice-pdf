"""What the engines return, and the output files they own."""

import re
from pathlib import Path
from typing import NamedTuple


class ExtractionResult(NamedTuple):
    """Outcome of an extraction: number of tables and pages (from 1) that failed.

    The last two fields are None when the engine does not check the columns: only tagged does.
    """

    tables: int
    failed_pages: tuple = ()
    misplaced_cells: tuple | None = None
    unchecked_pages: tuple | None = None


class OutputFile(NamedTuple):
    path: Path
    page: int | None  # None for {stem}_table{n}.csv, written by the tagged engine
    table: int


def list_table_files(output_dir, stem):
    """Return the table CSVs of one PDF, sorted by page and table. Other files are ignored."""
    name = re.compile(re.escape(stem) + r"(?:_page(\d+))?_table(\d+)\.csv")
    files = []
    for path in Path(output_dir).glob("*.csv"):
        match = name.fullmatch(path.name)
        if match:
            page = int(match[1]) if match[1] else None
            files.append(OutputFile(path, page, int(match[2])))
    return sorted(files, key=lambda f: (f.page or 0, f.table))


def delete_outputs(output_dir, stem):
    """Delete the CSVs that alice-pdf wrote for one PDF, and return their paths."""
    paths = [f.path for f in list_table_files(output_dir, stem)]
    merged = Path(output_dir) / f"{stem}_merged.csv"
    if merged.exists():
        paths.append(merged)
    for path in paths:
        path.unlink()
    return paths


def delete_last_page(output_dir, stem, page_numbers):
    """Delete the most recent page if it is about to be redone: an interruption may have cut it short.

    All its tables are deleted: with one left, the page would count as done and the others be lost.
    """
    files = [f for f in list_table_files(output_dir, stem) if f.page is not None]
    if not files:
        return []
    last = max(files, key=lambda f: f.path.stat().st_mtime_ns).page
    if last not in page_numbers:
        return []
    paths = [f.path for f in files if f.page == last]
    for path in paths:
        path.unlink()
    return paths
