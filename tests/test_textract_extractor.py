"""Tests for the Textract response parser. No network."""

from unittest.mock import Mock

from alice_pdf.textract_extractor import extract_tables_with_textract_api


def table(name, rows):
    """Build the blocks of one table as Textract returns them."""
    blocks, cells = [], []
    for r, row in enumerate(rows, start=1):
        for c, text in enumerate(row, start=1):
            cell, word = f"{name}-{r}-{c}", f"{name}-{r}-{c}-w"
            cells.append(cell)
            blocks.append({"BlockType": "CELL", "Id": cell, "RowIndex": r, "ColumnIndex": c, "Confidence": 99,
                           "Relationships": [{"Type": "CHILD", "Ids": [word]}]})
            blocks.append({"BlockType": "WORD", "Id": word, "Text": text})
    return [{"BlockType": "TABLE", "Id": name, "Relationships": [{"Type": "CHILD", "Ids": cells}]}] + blocks


def test_each_table_of_a_page_has_its_own_cells():
    client = Mock()
    client.analyze_document.return_value = {
        "Blocks": table("t1", [["A", "B"], ["1", "2"], ["3", "4"]]) + table("t2", [["C"], ["5"]])
    }
    assert extract_tables_with_textract_api(client, b"", 0)["tables"] == [
        {"headers": ["A", "B"], "rows": [["1", "2"], ["3", "4"]]},
        {"headers": ["C"], "rows": [["5"]]},
    ]
