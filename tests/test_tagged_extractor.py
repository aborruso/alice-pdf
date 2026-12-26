"""Tests for the tagged engine, on PDFs built by tests/fixtures/tagged/build.py."""

import csv
import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from alice_pdf.cli import main
from alice_pdf.tagged_extractor import _check_row, extract_tables_with_tagged, has_tagged_tables

FIXTURES = Path(__file__).parent / "fixtures" / "tagged"


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def test_header_levels_spans_and_line_breaks(tmp_path):
    """LibreOffice PDF: two tables on one page, TH, RowSpan, ColSpan."""
    assert extract_tables_with_tagged(FIXTURES / "libreoffice.pdf", tmp_path).tables == 2
    assert read(tmp_path / "libreoffice_table0.csv") == [
        ["page", "Nome", "Valori 2024", "Valori 2025"],
        ["1", "Alfa beta", "1", ""],
        ["1", "Alfa beta", "3", "4"],
        ["1", "Gamma", "prima riga seconda", "prima riga seconda"],
    ]
    assert read(tmp_path / "libreoffice_table1.csv") == [
        ["page", "A", "B"],
        ["1", "uno due", "x"],
    ]


def test_table_across_pages_is_one_csv(tmp_path):
    assert extract_tables_with_tagged(FIXTURES / "typst_multipage.pdf", tmp_path).tables == 1
    rows = read(tmp_path / "typst_multipage_table0.csv")
    assert rows[:3] == [
        ["page", "Nome", "Valori doppi", "Valori doppi_1"],
        ["1", "Alfa beta", "1", ""],
        ["1", "Alfa beta", "3", "4"],
    ]
    assert [r[1:] for r in rows[3:]] == [[f"riga {i}", "", f"v{i}"] for i in range(12)]
    pages = [int(r[0]) for r in rows[1:]]
    assert pages == sorted(pages) and set(pages) == {1, 2, 3}


def test_pages_filter_keeps_header_of_excluded_page(tmp_path):
    extract_tables_with_tagged(FIXTURES / "typst_multipage.pdf", tmp_path / "all")
    extract_tables_with_tagged(FIXTURES / "typst_multipage.pdf", tmp_path / "some", pages="2-3")
    everything = read(tmp_path / "all" / "typst_multipage_table0.csv")
    some = read(tmp_path / "some" / "typst_multipage_table0.csv")
    assert some == [everything[0]] + [r for r in everything[1:] if r[0] in ("2", "3")]


def test_pages_out_of_range(tmp_path):
    with pytest.raises(ValueError, match="No valid pages selected"):
        extract_tables_with_tagged(FIXTURES / "typst_multipage.pdf", tmp_path, pages="9")


def test_role_map_ragged_rows_and_nested_table(tmp_path, caplog):
    assert extract_tables_with_tagged(FIXTURES / "custom_tags.pdf", tmp_path).tables == 3
    assert read(tmp_path / "custom_tags_table0.csv") == [
        ["page", "Codice", "Nome", "Nome_1", "col_3"],
        ["1", "unita", "unita", "c", ""],
        ["1", "solo una", "", "", ""],
        ["1", "1", "2", "3", "4"],
    ]
    assert "different number of cells" in caplog.text
    # The nested table gets its own file and is not repeated in the outer cell
    assert read(tmp_path / "custom_tags_table1.csv") == [
        ["page", "col_0", "col_1", "col_2"],
        ["1", "x", "", ""],
        ["1", "a", "b", ""],
        ["1", "d", "e", "f"],
    ]
    assert read(tmp_path / "custom_tags_table2.csv") == [["page", "H1", "H2"], ["1", "n1", "n2"]]


def test_merge(tmp_path):
    extract_tables_with_tagged(FIXTURES / "libreoffice.pdf", tmp_path, merge_output=True)
    merged = read(tmp_path / "libreoffice_merged.csv")
    assert merged[0] == ["page", "Nome", "Valori_2024", "Valori_2025", "A", "B"]
    assert merged[1] == ["1", "Alfa beta", "1", "", "", ""]
    assert merged[-1] == ["1", "", "", "", "uno due", "x"]


def test_previous_output_is_replaced(tmp_path):
    stale = [tmp_path / f"libreoffice_table{n}.csv" for n in (0, 7)]
    other = tmp_path / "libreoffice_table0_notes.csv"
    for f in stale + [other]:
        f.write_text("old")
    extract_tables_with_tagged(FIXTURES / "libreoffice.pdf", tmp_path)
    assert read(stale[0])[0][0] == "page"
    assert not stale[1].exists()
    assert other.read_text() == "old"


@pytest.mark.parametrize("name, reason", [("untagged", "is not tagged"), ("no_tables", "no tables")])
def test_cli_error_without_tagged_tables(tmp_path, capsys, name, reason):
    previous = tmp_path / f"{name}_table0.csv"
    previous.write_text("old")
    argv = ["alice-pdf", str(FIXTURES / f"{name}.pdf"), str(tmp_path), "--engine", "tagged"]
    with patch.object(sys, "argv", argv):
        assert main() == 1
    error = capsys.readouterr().err
    assert reason in error
    assert "--engine pdfplumber" in error
    assert previous.read_text() == "old"


def test_cli_routes_to_tagged(tmp_path):
    argv = ["alice-pdf", str(FIXTURES / "libreoffice.pdf"), str(tmp_path), "--engine", "tagged", "--merge"]
    with patch.object(sys, "argv", argv), patch.dict("os.environ", {"MISTRAL_API_KEY": "k"}):
        assert main() == 0
    assert (tmp_path / "libreoffice_merged.csv").exists()


def test_cli_rejects_options_of_other_engines(tmp_path):
    argv = ["alice-pdf", "x.pdf", str(tmp_path), "--engine", "tagged", "--camelot-flavor", "stream"]
    with patch.object(sys, "argv", argv), pytest.raises(SystemExit) as exc_info:
        main()
    assert exc_info.value.code == 2


HINT = "--engine tagged"


@pytest.mark.parametrize("name, expected", [
    ("libreoffice", True),
    ("typst_multipage", True),
    ("custom_tags", True),
    ("no_tables", False),
    ("untagged", False),
    ("missing_file", False),
])
def test_has_tagged_tables(name, expected):
    assert has_tagged_tables(FIXTURES / f"{name}.pdf") is expected


@pytest.mark.parametrize("name, hinted", [("libreoffice", True), ("untagged", False)])
def test_other_engines_hint_at_tagged(tmp_path, caplog, name, hinted):
    argv = ["alice-pdf", str(FIXTURES / f"{name}.pdf"), str(tmp_path), "--engine", "pdfplumber"]
    with patch.object(sys, "argv", argv), caplog.at_level("INFO"):
        assert main() == 0
    assert (HINT in caplog.text) is hinted


def test_tagged_engine_does_not_hint_at_itself(tmp_path, caplog):
    argv = ["alice-pdf", str(FIXTURES / "libreoffice.pdf"), str(tmp_path), "--engine", "tagged"]
    with patch.object(sys, "argv", argv), caplog.at_level("INFO"):
        assert main() == 0
    assert HINT not in caplog.text


# --- declared column against position on the page ---

RENTS = FIXTURES.parents[2] / "sample" / "_05112025153637.pdf"


def test_misplaced_cells_are_reported_and_left_in_place(tmp_path):
    """In this PDF, made by Excel, the tags of two rows are wrong."""
    result = extract_tables_with_tagged(RENTS, tmp_path)
    assert result.unchecked_pages == ()
    assert {(c["page"], c["row"]) for c in result.misplaced_cells} == {(11, 157), (12, 160)}
    assert len(result.misplaced_cells) == 8
    first = result.misplaced_cells[0]
    assert first["path"] == str(tmp_path / f"{RENTS.stem}_table0.csv")
    assert first["text"] == "€ 9.221,59"
    assert (first["column"], first["actual_column"]) == (
        "P IVA / COD. FISC. beneficiario (solo per canoni versati)", "IMPORTO"
    )
    row = read(tmp_path / f"{RENTS.stem}_table0.csv")[157]
    assert row[3] == "€ 9.221,59"


def test_misplaced_row_number_follows_the_csv(tmp_path):
    result = extract_tables_with_tagged(RENTS, tmp_path, pages="12")
    rows = read(tmp_path / f"{RENTS.stem}_table0.csv")
    assert {c["page"] for c in result.misplaced_cells} == {12}
    for cell in result.misplaced_cells:
        assert rows[cell["row"]][rows[0].index(cell["column"])] == cell["text"]


@pytest.mark.parametrize("name", ["libreoffice", "typst_multipage"])
def test_correct_tags_with_merged_cells_are_not_reported(tmp_path, name):
    result = extract_tables_with_tagged(FIXTURES / f"{name}.pdf", tmp_path)
    assert (result.misplaced_cells, result.unchecked_pages) == ((), ())


def test_tables_without_borders_are_not_checked(tmp_path):
    result = extract_tables_with_tagged(FIXTURES / "custom_tags.pdf", tmp_path)
    assert (result.misplaced_cells, result.unchecked_pages) == ((), (1,))


def test_cli_reports_misplaced_cells(tmp_path, capsys):
    argv = ["alice-pdf", str(RENTS), str(tmp_path), "--engine", "tagged", "--json"]
    with patch.object(sys, "argv", argv):
        assert main() == 0
    out, err = capsys.readouterr()
    result = json.loads(out)
    assert len(result["misplaced_cells"]) == 8
    assert result["unchecked_pages"] == []
    assert "8 cell(s) may be in the wrong column" in err


def test_cli_other_engines_do_not_check(tmp_path, capsys):
    argv = ["alice-pdf", str(FIXTURES / "libreoffice.pdf"), str(tmp_path), "--engine", "pdfplumber", "--json"]
    with patch.object(sys, "argv", argv):
        assert main() == 0
    result = json.loads(capsys.readouterr().out)
    assert (result["misplaced_cells"], result["unchecked_pages"]) == (None, None)


def check(borders, cells):
    """Run the column check on one row: cells are (declared column, x0, x1), one per column at most."""
    lines = [(x, 0, 20) for x in borders]
    found = {c: ("t", [{"x0": x0, "x1": x1, "top": 5, "bottom": 15}], False) for c, x0, x1 in cells}
    return _check_row(lines, list(range(len(borders) - 1)), found)


def test_check_row():
    borders = [0, 100, 200, 300]
    assert check(borders, [(0, 10, 50), (1, 110, 150)]) == ([], False)
    assert check(borders, [(2, 110, 150)]) == ([(2, 1, "t")], False)
    assert check(borders, [(0, 110, 150), (1, 10, 50)]) == ([(0, 1, "t"), (1, 0, "t")], False)
    # Text that overflows its cell on the left or on the right
    assert check(borders, [(1, 90, 180), (2, 210, 390)]) == ([], False)


def test_check_row_gives_up_when_the_lines_are_not_those_of_the_table():
    borders = [0, 100, 200, 300]
    # Two cells inside the same borders, as in a chart with a frame
    assert check(borders, [(0, 110, 120), (1, 130, 140)]) == ([], True)
    # The whole row moved by the same step: a border is missing on one side
    assert check(borders, [(1, 10, 50), (2, 110, 150)]) == ([], True)
