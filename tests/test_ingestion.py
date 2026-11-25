import hashlib
from pathlib import Path

import pytest
from openpyxl import Workbook

from src.config import Source
from src.ingestion.data_loader import load_table


def test_csv_preserves_original_cells_and_fingerprint(tmp_path: Path) -> None:
    path = tmp_path / "inventory.csv"
    original = b"SKU,Amount\n001,0\n002,\n003,NA\n"
    path.write_bytes(original)
    table = load_table(Source("inventory", path, "item", columns={"SKU": "item_id"}))
    assert table.frame["item_id"].tolist() == ["001", "002", "003"]
    assert table.frame["Amount"].tolist() == ["0", "", "NA"]
    assert list(table.frame.index) == [1, 2, 3]
    assert table.sha256 == hashlib.sha256(original).hexdigest()
    assert path.read_bytes() == original


def test_excel_uses_selected_sheet(tmp_path: Path) -> None:
    path = tmp_path / "inventory.xlsx"
    book = Workbook()
    sheet = book.create_sheet("Stock")
    sheet.append(["SKU", "Amount"])
    sheet.append(["001", 0])
    sheet.append(["002", None])
    book.save(path)
    before = path.read_bytes()
    table = load_table(Source("stock", path, "item", sheet="Stock"))
    assert table.frame["SKU"].tolist() == ["001", "002"]
    assert table.frame["Amount"].tolist() == [0, None]
    with pytest.raises(ValueError, match="existing worksheet"):
        load_table(Source("stock", path, "item", sheet="Other"))
    assert path.read_bytes() == before


@pytest.mark.parametrize("data, message", [
    (b"A,A\n1,2\n", "ambiguous"),
    (b"A,B\n1\n", "Record 1"),
    (b"A\n\xff\n", "decode"),
])
def test_csv_rejects_unreadable_inputs(tmp_path: Path, data: bytes, message: str) -> None:
    path = tmp_path / "bad.csv"
    path.write_bytes(data)
    with pytest.raises(ValueError, match=message):
        load_table(Source("bad", path, "row"))


def test_csv_rejects_colliding_aliases(tmp_path: Path) -> None:
    path = tmp_path / "inventory.csv"
    path.write_text("SKU,item_id\n001,002\n", encoding="utf-8")
    with pytest.raises(ValueError, match="mapping creates duplicate"):
        load_table(Source("inventory", path, "item", columns={"SKU": "item_id"}))
