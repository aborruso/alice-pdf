"""The contract stated by `alice-pdf --help`: channels, exit codes, JSON, deletions. No network."""

import json
import re
import shutil
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from alice_pdf import cli
from alice_pdf.results import ExtractionResult

ROOT = Path(__file__).parent.parent
TWO_TABLES = ROOT / "tests" / "fixtures" / "tagged" / "libreoffice.pdf"
THREE_PAGES = ROOT / "tests" / "fixtures" / "tagged" / "typst_multipage.pdf"
NO_TABLES = ROOT / "tests" / "fixtures" / "tagged" / "no_tables.pdf"
UNTAGGED = ROOT / "tests" / "fixtures" / "tagged" / "untagged.pdf"


@pytest.fixture(autouse=True)
def no_credentials(monkeypatch):
    monkeypatch.setenv("ALICE_PDF_IGNORE_ENV", "1")
    for name in ("MISTRAL_API_KEY", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_DEFAULT_REGION"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def run(capsys):
    def _run(*args):
        with patch.object(sys, "argv", ["alice-pdf", *map(str, args)]):
            try:
                code = cli.main()
            except SystemExit as e:
                code = e.code
        out, err = capsys.readouterr()
        return code, out, err
    return _run


# --- help ---

@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_help_on_stdout(run, flag):
    code, out, err = run(flag)
    assert (code, err) == (0, "")
    assert out == cli.HELP


def test_help_lists_every_option_and_choice():
    for action in cli.build_parser()._actions:
        for option in action.option_strings:
            assert re.search(rf"(?<![\w-]){re.escape(option)}(?![\w-])", cli.HELP), option
        for choice in action.choices or []:
            assert re.search(rf"(?<![\w-]){re.escape(choice)}(?![\w-])", cli.HELP), choice
        if isinstance(action.default, int) and not isinstance(action.default, bool):
            assert f"default {action.default}" in cli.HELP, action.dest


# --- invalid usage: exit 2, nothing written ---

@pytest.mark.parametrize("args, message", [
    (["--pages", "foo"], "--pages"),
    (["--pages", "0"], "--pages"),
    (["--pages", "3-1"], "--pages"),
    (["--pages", "1,"], "--pages"),
    (["--pages", "99"], "3 page(s)"),
    (["--pages", "2-99"], "3 page(s)"),
    (["--engine", "zz"], "--engine"),
    (["--foo"], "--foo"),
    (["--dpi", "0"], "--dpi"),
    (["--timeout-ms", "-1"], "--timeout-ms"),
    (["--pdfplumber-min-rows", "x", "--engine", "pdfplumber"], "--pdfplumber-min-rows"),
    (["--schema", "a.yaml"], "--engine mistral"),
    (["--api-key", "k"], "--engine mistral"),
    (["--engine", "tagged", "--camelot-flavor", "stream"], "--engine camelot"),
    (["--engine", "pdfplumber", "--camelot-join-rows"], "--engine camelot"),
])
def test_invalid_usage(run, tmp_path, args, message):
    code, out, err = run(THREE_PAGES, tmp_path / "out", *args)
    assert (code, out) == (2, "")
    last = err.strip().splitlines()[-1]
    assert last.startswith("alice-pdf: usage error: ")
    assert message in last
    assert not (tmp_path / "out").exists()


def test_missing_arguments(run):
    code, out, err = run()
    assert (code, out) == (2, "")
    assert err.startswith("alice-pdf: usage error: ")


# --- runtime errors: exit 1 ---

@pytest.mark.parametrize("engine", ["camelot", "pdfplumber", "tagged"])
def test_missing_and_unreadable_pdf(run, tmp_path, engine):
    broken = tmp_path / "broken.pdf"
    broken.write_text("not a pdf")
    text = tmp_path / "text.txt"
    text.write_text("not a pdf")
    for path in (tmp_path / "nope.pdf", broken, text, tmp_path):
        code, out, err = run(path, tmp_path / "out", "--engine", engine)
        assert (code, out) == (1, "")
        assert err.strip().splitlines()[-1].startswith("alice-pdf: error: ")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("engine", ["mistral", "mistral-ocr"])
def test_missing_api_key(run, tmp_path, engine):
    code, out, err = run(TWO_TABLES, tmp_path / "out", "--engine", engine)
    assert (code, out) == (1, "")
    assert "MISTRAL_API_KEY" in err.strip().splitlines()[-1]


def test_missing_schema_is_reported_before_the_network(run, tmp_path):
    with patch.object(cli, "extract_tables") as extract:
        code, _, err = run(TWO_TABLES, tmp_path, "--engine", "mistral", "--api-key", "k", "--schema", "nope.yaml")
    assert code == 1
    assert "nope.yaml" in err.strip().splitlines()[-1]
    extract.assert_not_called()


def test_untagged_pdf_json_error(run, tmp_path):
    code, out, err = run(UNTAGGED, tmp_path, "--engine", "tagged", "--json")
    assert code == 1
    result = json.loads(out)
    assert "is not tagged" in result["error"]
    assert result["files"] == []
    assert "alice-pdf: error: " in err


@pytest.mark.parametrize("engine, target", [
    ("mistral", "alice_pdf.extractor.Mistral"),
    ("mistral-ocr", "alice_pdf.mistral_ocr_extractor.Mistral"),
])
def test_failed_pages_are_an_error(run, tmp_path, engine, target):
    with patch(target) as client:
        client.return_value.chat.complete.side_effect = RuntimeError("401 Unauthorized")
        client.return_value.ocr.process.side_effect = RuntimeError("401 Unauthorized")
        code, out, err = run(TWO_TABLES, tmp_path, "--engine", engine, "--api-key", "k", "--json")
    assert code == 1
    assert json.loads(out)["failed_pages"] == [1]
    assert err.strip().splitlines()[-1].startswith("alice-pdf: error: 1 of 1 page(s) failed: 1")


# --- results ---

def test_text_output_is_the_list_of_files(run, tmp_path):
    code, out, err = run(TWO_TABLES, tmp_path, "--engine", "tagged", "--merge")
    assert code == 0
    assert out.splitlines() == [
        str(tmp_path / "libreoffice_table0.csv"),
        str(tmp_path / "libreoffice_table1.csv"),
        str(tmp_path / "libreoffice_merged.csv"),
    ]
    assert err


def test_json_output(run, tmp_path):
    code, out, _ = run(TWO_TABLES, tmp_path, "--engine", "tagged", "--merge", "--json")
    assert code == 0
    assert json.loads(out) == {
        "pdf": str(TWO_TABLES),
        "engine": "tagged",
        "page_count": 1,
        "pages": [1],
        "failed_pages": [],
        "has_tagged_tables": True,
        "files": [
            {"path": str(tmp_path / "libreoffice_table0.csv"), "page": None, "rows": 3,
             "columns": ["page", "Nome", "Valori 2024", "Valori 2025"], "reused": False},
            {"path": str(tmp_path / "libreoffice_table1.csv"), "page": None, "rows": 1,
             "columns": ["page", "A", "B"], "reused": False},
        ],
        "merged": str(tmp_path / "libreoffice_merged.csv"),
        "misplaced_cells": [],
        "unchecked_pages": [],
        "error": None,
    }


def test_no_tables(run, tmp_path):
    code, out, _ = run(NO_TABLES, tmp_path)
    assert (code, out) == (0, "no tables found\n")
    code, out, _ = run(NO_TABLES, tmp_path, "--json", "--merge")
    result = json.loads(out)
    assert (code, result["files"], result["merged"], result["error"]) == (0, [], None, None)


@pytest.mark.parametrize("engine", ["camelot", "pdfplumber"])
def test_all_tables_of_a_page_are_saved(run, tmp_path, engine):
    """Camelot used to skip every table after the first of each page."""
    code, out, _ = run(TWO_TABLES, tmp_path, "--engine", engine)
    assert code == 0
    assert [Path(p).name for p in out.splitlines()] == [
        "libreoffice_page1_table0.csv", "libreoffice_page1_table1.csv"
    ]
    again = json.loads(run(TWO_TABLES, tmp_path, "--engine", engine, "--json", "--merge")[1])
    assert [f["reused"] for f in again["files"]] == [True, True]


def test_camelot_joins_rows_only_on_request(run, tmp_path):
    _, out, err = run(THREE_PAGES, tmp_path / "default", "--json")
    assert sum(f["rows"] for f in json.loads(out)["files"]) == 14
    assert "joined to the next row" not in err
    _, out, err = run(THREE_PAGES, tmp_path / "join", "--camelot-join-rows", "--json")
    assert sum(f["rows"] for f in json.loads(out)["files"]) < 14
    assert "joined to the next row" in err


def test_reuse_is_reported(run, tmp_path):
    run(TWO_TABLES, tmp_path, "--engine", "camelot")
    code, out, err = run(TWO_TABLES, tmp_path, "--engine", "pdfplumber", "--json")
    assert code == 0
    assert all(f["reused"] for f in json.loads(out)["files"])
    assert "--no-resume" in err


def test_only_files_of_selected_pages_are_listed(run, tmp_path):
    run(THREE_PAGES, tmp_path, "--engine", "pdfplumber")
    result = json.loads(run(THREE_PAGES, tmp_path, "--engine", "pdfplumber", "--pages", "2-3,3", "--json")[1])
    assert result["pages"] == [2, 3]
    assert {f["page"] for f in result["files"]} == {2, 3}


# --- engines and deletions ---

def test_api_key_in_environment_does_not_select_mistral(run, tmp_path, monkeypatch):
    monkeypatch.setenv("MISTRAL_API_KEY", "k")
    with patch.object(cli, "extract_tables") as mistral:
        code, out, _ = run(TWO_TABLES, tmp_path, "--json")
    assert (code, json.loads(out)["engine"]) == (0, "camelot")
    mistral.assert_not_called()


@pytest.mark.parametrize("engine", ["camelot", "pdfplumber", "tagged", "mistral", "mistral-ocr"])
def test_no_resume_deletes_only_files_of_this_pdf(run, tmp_path, engine):
    pdf = tmp_path / "doc.pdf"
    shutil.copy(TWO_TABLES, pdf)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    kept = ["mine.csv", "doc.csv", "doc_table0_notes.csv", "doc2_page1_table0.csv", "doc_page1_table0.csv.bak"]
    deleted = ["doc_page1_table9.csv", "doc_page7_table0.csv", "doc_table9.csv", "doc_merged.csv"]
    for name in kept + deleted:
        (out_dir / name).write_text("old")
    key = ["--api-key", "k"] if engine.startswith("mistral") else []
    with patch("alice_pdf.extractor.Mistral") as a, patch("alice_pdf.mistral_ocr_extractor.Mistral") as b:
        a.return_value.chat.complete.side_effect = RuntimeError("401")
        b.return_value.ocr.process.side_effect = RuntimeError("401")
        run(pdf, out_dir, "--engine", engine, "--no-resume", *key)
    assert all((out_dir / name).read_text() == "old" for name in kept)
    assert not any((out_dir / name).exists() for name in deleted)


def test_nothing_is_deleted_when_the_key_is_missing(run, tmp_path):
    old = tmp_path / "libreoffice_page1_table0.csv"
    old.write_text("old")
    assert run(TWO_TABLES, tmp_path, "--engine", "mistral", "--no-resume")[0] == 1
    assert old.read_text() == "old"


def test_logs_in_the_current_folder_are_not_touched(run, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("alice_run.log").write_text("mine")
    run("--help")
    run(TWO_TABLES, tmp_path / "out")
    assert Path("alice_run.log").read_text() == "mine"


def test_last_page_is_redone_only_if_selected(run, tmp_path):
    """mistral and textract redo the most recent page, which may be incomplete."""
    old = [tmp_path / f"typst_multipage_page2_table{n}.csv" for n in (0, 1)]
    for f in old:
        f.write_text("page,a\n2,x\n")
    with patch("alice_pdf.extractor.Mistral") as client:
        client.return_value.chat.complete.side_effect = RuntimeError("401")
        run(THREE_PAGES, tmp_path, "--engine", "mistral", "--api-key", "k", "--pages", "1")
        assert all(f.exists() for f in old)
        run(THREE_PAGES, tmp_path, "--engine", "mistral", "--api-key", "k", "--pages", "2")
        assert not any(f.exists() for f in old)


def test_result_defaults():
    assert ExtractionResult(3).failed_pages == ()
