from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import Workbook

from src.cleaning.data_cleaner import clean_tables
from src.config import Source
from src.ingestion.data_loader import load_table
from src.profiling.data_profiler import profile_table


@pytest.mark.parametrize("encoding, delimiter, word, detected", [
    ("utf-8", ",", "Málaga", "utf-8"),
    ("utf-8-sig", ";", "Málaga", "utf-8-sig"),
    ("cp1252", "\t", "Price €", "cp1252"),
    ("latin-1", "|", "Café", "cp1252"),
])
def test_csv_detection_preserves_original(tmp_path, encoding, delimiter, word, detected):
    path = tmp_path / "source.csv"
    original = f"Label{delimiter}ID\n{word}{delimiter}001\n".encode(encoding)
    path.write_bytes(original)
    table = load_table(Source("test", path, "row", encoding="auto", delimiter="auto"))
    assert (table.source.encoding, table.source.delimiter) == (detected, delimiter)
    assert table.frame.iloc[0].tolist() == [word, "001"]
    assert path.read_bytes() == original
    manual = Source("test", path, "row", encoding=encoding, delimiter=delimiter)
    assert load_table(manual).frame.equals(table.frame)


def test_auto_encoding_reports_latin1_fallback(tmp_path):
    path = tmp_path / "source.csv"
    path.write_bytes(b"col\n\x81\n")
    table = load_table(Source("test", path, "row", encoding="auto"))
    assert table.source.encoding == "latin-1"
    assert table.ingestion_warnings
    assert table.frame.iloc[0, 0] == "\x81"


def test_ambiguous_or_ragged_csv_requires_manual_review(tmp_path):
    path = tmp_path / "source.csv"
    for value in ("a;b,c\n1;2,3\n", "a;b\n1;2\n3\n"):
        path.write_text(value, encoding="utf-8")
        with pytest.raises(ValueError, match="Select a delimiter explicitly"):
            load_table(Source("test", path, "row", delimiter="auto"))


def test_csv_logical_header_and_locale_are_shared_with_cleaning(tmp_path):
    path = tmp_path / "source.csv"
    path.write_text('Notes\nSKU;Price\n001;"1.234,50"\n002;"12.34,50"\n003;\n', encoding="utf-8")
    source = Source("test", path, "row", delimiter="auto", header_row=2, decimal_separator=",",
                    thousands_separator=".", columns={"SKU": "sku", "Price": "price"},
                    types={"sku": "string", "price": "decimal"}, primary_key=("sku",))
    table = load_table(source)
    profile = profile_table(table)
    assert profile["column_profiles"]["sku"]["candidate_type"] == "text"
    assert profile["column_profiles"]["price"]["mixed_numeric_values"]
    assert profile["column_profiles"]["price"]["numeric_distribution"]["max"] == 1234.5
    assert profile["column_profiles"]["price"]["missing_count"] == 1
    result = clean_tables({"test": table}, {"test": {"required": ["price"]}})
    assert result.accepted["test"]["price"].tolist() == [Decimal("1234.50")]
    assert result.quarantine["test"]["price"].tolist() == ["12.34,50", ""]
    assert table.frame["sku"].tolist() == ["001", "002", "003"]


def test_excel_alternative_header_and_multiple_sheets(tmp_path: Path):
    path = tmp_path / "source.xlsx"
    book = Workbook()
    for sheet_name in ("Orders", "Stock"):
        sheet = book.create_sheet(sheet_name)
        sheet.append(["Report metadata"])
        sheet.append(["Code", "Quantity"])
        sheet.append(["002", 7])
    book.save(path)
    original = path.read_bytes()
    for name in ("Orders", "Stock"):
        table = load_table(Source(name, path, "row", sheet=name, header_row=2))
        assert table.source_headers == ("Code", "Quantity")
        assert table.frame.iloc[0].tolist() == ["002", 7]
    assert path.read_bytes() == original
