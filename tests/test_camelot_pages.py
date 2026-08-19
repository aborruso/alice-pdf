"""Tests for the Camelot page selection guard."""

import pytest

from alice_pdf.camelot_extractor import _parse_page_numbers, _selected_pages

SINGLE_PAGE_PDF = "sample/test.pdf"


def test_parse_page_numbers():
    assert _parse_page_numbers("all", 3) == [1, 2, 3]
    assert _parse_page_numbers("2", 3) == [2]
    assert _parse_page_numbers("1-3", 5) == [1, 2, 3]
    assert _parse_page_numbers("1,3-4", 5) == [1, 3, 4]


def test_selected_pages_keeps_all_untouched():
    assert _selected_pages(SINGLE_PAGE_PDF, "all") == "all"


def test_selected_pages_drops_pages_beyond_the_last_one():
    # sample/test.pdf has a single page: camelot would raise a bare IndexError
    assert _selected_pages(SINGLE_PAGE_PDF, "1-2") == "1"


def test_selected_pages_raises_when_nothing_is_left():
    with pytest.raises(ValueError, match="No valid pages selected"):
        _selected_pages(SINGLE_PAGE_PDF, "5-7")
