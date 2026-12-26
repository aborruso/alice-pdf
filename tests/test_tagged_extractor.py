"""Tests for the tagged engine, on PDFs built by tests/fixtures/tagged/build.py."""

import csv
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from alice_pdf.cli import main
from alice_pdf.tagged_extractor import extract_tables_with_tagged, has_tagged_tables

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
