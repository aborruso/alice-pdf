"""Tests for the Mistral OCR table parsers."""

from alice_pdf.mistral_ocr_extractor import (
    count_html_header_rows,
    parse_html_table_to_dataframe,
    parse_markdown_table_to_dataframe,
)


TWO_LEVEL_HTML = (
    "<table><thead>"
    '<tr><th rowspan="2">Country</th><th colspan="2">Higher Education</th></tr>'
    "<tr><th>KA 1</th><th>KA 2</th></tr>"
    "</thead>"
    "<tr><td>BE</td><td>39.173.362</td><td>1.622.787</td></tr>"
    "<tr><td>BG</td><td>24.458.081</td><td>1.322.716</td></tr>"
    "</table>"
)

SINGLE_LEVEL_HTML = (
    "<table><thead><tr><th>Country</th><th>Total</th></tr></thead>"
    "<tr><td>BE</td><td>40.796.149</td></tr></table>"
)

TWO_LEVEL_MARKDOWN = """|  Country | Higher Education |   |
| --- | --- | --- |
|   |  KA 1 | KA 2 |
|  BE | 39.173.362 | 1.622.787 |
|  BG | 24.458.081 | 1.322.716 |
"""

SINGLE_LEVEL_MARKDOWN = """| Country | Total |
| --- | --- |
| BE | 40.796.149 |
"""


def test_count_html_header_rows():
    assert count_html_header_rows(TWO_LEVEL_HTML) == 2
    assert count_html_header_rows(SINGLE_LEVEL_HTML) == 1
    assert count_html_header_rows("<table><tr><td>x</td></tr></table>") == 1


def test_html_two_level_header_is_not_kept_as_data():
    df = parse_html_table_to_dataframe(TWO_LEVEL_HTML)
    assert list(df.columns) == ["Country", "Higher Education - KA 1", "Higher Education - KA 2"]
    assert len(df) == 2
    assert list(df.iloc[0]) == ["BE", "39.173.362", "1.622.787"]


def test_html_single_level_header_unchanged():
    df = parse_html_table_to_dataframe(SINGLE_LEVEL_HTML)
    assert list(df.columns) == ["Country", "Total"]
    assert len(df) == 1


def test_markdown_two_level_header_is_merged():
    df = parse_markdown_table_to_dataframe(TWO_LEVEL_MARKDOWN)
    assert list(df.columns) == ["Country", "Higher Education - KA 1", "Higher Education - KA 2"]
    assert len(df) == 2
    assert list(df.iloc[0]) == ["BE", "39.173.362", "1.622.787"]


def test_markdown_single_level_header_keeps_every_row():
    df = parse_markdown_table_to_dataframe(SINGLE_LEVEL_MARKDOWN)
    assert list(df.columns) == ["Country", "Total"]
    assert len(df) == 1
    assert list(df.iloc[0]) == ["BE", "40.796.149"]


def test_markdown_empty_content_returns_empty_dataframe():
    assert parse_markdown_table_to_dataframe("no table here").empty
