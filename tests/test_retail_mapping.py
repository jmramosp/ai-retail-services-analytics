from services.dashboard_data import missing_retail_kpi_inputs, suggest_retail_mapping


def test_aliases_are_scoped_to_the_existing_contract():
    headers = ["SKU", "Fecha Venta", "Cantidad", "Precio Unitario", "Total Sales", "Importe Venta"]
    suggestions, ambiguous = suggest_retail_mapping(headers, "single", "lines")
    assert suggestions == {"item_id": "SKU", "order_date": "Fecha Venta",
                           "quantity": "Cantidad", "unit_price": "Precio Unitario"}
    assert not ambiguous
    assert suggest_retail_mapping(["SKU", "Precio Unitario"], "related", "sales_lines_raw")[0] == {
        "item_id": "SKU", "unit_price_eur": "Precio Unitario"}
    assert suggest_retail_mapping(["Total Sales", "Importe Venta"], "single", "lines") == ({}, {})


def test_exact_matches_win_and_competing_aliases_require_selection():
    assert suggest_retail_mapping(["item_id", "SKU", "Product Code"], "single", "lines") == (
        {"item_id": "item_id"}, {})
    assert suggest_retail_mapping(["SKU", "Product Code"], "single", "lines") == (
        {}, {"item_id": ["SKU", "Product Code"]})


def test_kpi_coverage_is_separate_from_required_file_fields():
    columns = ["line_id", "order_id", "quantity", "unit_price", "discount"]
    missing = missing_retail_kpi_inputs(columns, "single", "EUR")
    assert "Revenue" not in missing and "Orders" not in missing
    assert missing["Gross margin"] == ["unit_cost"]
    assert missing["Service attachment rate"] == ["item_type"]
    assert missing_retail_kpi_inputs(columns, "single", "")["Revenue"] == ["currency"]


def test_portable_mapping_profile_round_trip():
    import json

    import pytest

    from services.dashboard_data import Upload, decode_mapping_profile, encode_mapping_profile

    upload = Upload("sensitive-filename.csv", b"secret input rows", encoding="latin-1", delimiter=";")
    raw = encode_mapping_profile({"lines": upload}, {"lines": {"Reference": "line_id"}}, "single", "eur")
    assert b"secret input rows" not in raw and b"sensitive-filename" not in raw
    result = decode_mapping_profile(raw, "single")
    assert result["currency"] == "EUR"
    assert result["tables"]["lines"]["reader"]["delimiter"] == ";"
    with pytest.raises(ValueError, match="current Retail layout"):
        decode_mapping_profile(raw, "related")
    result["tables"]["lines"]["columns"]["Other"] = "line_id"
    with pytest.raises(ValueError, match="overlapping"):
        decode_mapping_profile(json.dumps(result).encode(), "single")


def test_upload_profile_process_and_failed_replacement():
    from decimal import Decimal
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    from services.dashboard_data import Upload, encode_mapping_profile

    root = Path(__file__).resolve().parents[1]
    app = AppTest.from_file(str(root / "app.py")).run()
    app.switch_page("app_pages/upload.py").run()
    rows = b"Ref;Basket;Qty;Price;Discount\n001;A;2;10;0\n"
    upload = Upload("sales.csv", rows, encoding="utf-8", delimiter=";")
    mapping = {"Ref": "line_id", "Basket": "order_id", "Qty": "quantity",
               "Price": "unit_price", "Discount": "discount"}
    profile = encode_mapping_profile({"lines": upload}, {"lines": mapping}, "single", "EUR")
    app.file_uploader(key="profile:single").set_value(("profile.json", profile, "application/json")).run()
    app.button(key="apply:single").click().run()
    app.file_uploader(key="file:single:lines").set_value(("sales.csv", rows, "text/csv")).run()
    process = next(button for button in app.button if button.label == "Process Data & Generate Dashboard")
    assert not app.exception and not process.disabled
    process.click().run()
    assert not app.exception
    assert app.title[0].value == "Executive Dashboard"
    active = app.session_state["dataset"]
    assert active.fact.revenue.tolist() == [Decimal("20")]
    app.switch_page("app_pages/upload.py").run()
    invalid = rows.replace(b"001;A", b"001;")
    app.file_uploader(key="file:single:lines").set_value(("invalid.csv", invalid, "text/csv")).run()
    next(box for box in app.checkbox if box.label.startswith("Replace the active")).check().run()
    next(button for button in app.button if button.label == "Process Data & Generate Dashboard").click().run()
    assert not app.exception
    assert any("No transaction rows passed" in error.value for error in app.error)
    assert app.session_state["dataset"] is active
