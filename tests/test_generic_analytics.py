import json
from dataclasses import replace
from io import BytesIO

import pandas as pd
import pytest
from openpyxl import load_workbook

from services.dashboard_data import Upload, run_dataset
from services.generic_data import load_generic
from src.analytics.generic import aggregate_metric
from src.metadata.dictionary import confirm_column, export_dictionary, validate_metadata


def test_dictionary_confirms_evidence_and_exports_formats():
    data = load_generic(Upload(r"C:\Users\private\HR.csv",
                               b"Employee,Hours,Department\n001,5,Ops\n002,,HR\n003,5,Ops\n"), "employees")
    dictionary = data.processed_dictionary()
    assert dictionary.source_system == "unknown"
    assert dictionary.source_file == "HR.csv"
    employee, hours, department = dictionary.columns
    assert employee.possible_primary_key and employee.inferred_type == "text"
    assert hours.null_count == 1 and hours.duplicate_value_count == 1
    assert department.lineage[-1].operation == "typed_view"
    updated = confirm_column(dictionary, "hours", description="Approved hours", logical_type="number",
                             unit="hours", business_rules="Nonnegative")
    assert updated.columns[1].description_source == "user"
    assert updated.columns[1].inferred_type == hours.inferred_type
    payload = json.loads(export_dictionary(updated, "json"))
    assert payload["column_count"] == 3 and payload["source_system"] == "unknown"
    assert "private" not in str(payload) and "representative_values" not in str(payload)
    assert b"Approved hours" in export_dictionary(updated, "csv")
    workbook = load_workbook(BytesIO(export_dictionary(updated, "xlsx")), read_only=True)
    assert workbook.active.title == "Data Dictionary"
    workbook.close()
    with pytest.raises(ValueError):
        validate_metadata(replace(dictionary, columns=(employee, employee)))


@pytest.mark.parametrize("operation, expected", [
    ("SUM", 10), ("COUNT", 3), ("DISTINCT COUNT", 2), ("AVERAGE", 10 / 3),
    ("MIN", 2), ("MAX", 4), ("MEDIAN", 4),
])
def test_generic_aggregations(operation, expected):
    frame = pd.DataFrame({"units": [2., 4., 4., None]})
    result = aggregate_metric(frame, operation, dataset="inventory", measure="units", compatible_units=True)
    assert result.frame.value.iloc[0] == pytest.approx(expected)
    assert result.lineage["inputs"] == ["inventory.units"]


def test_generic_aggregation_currency_boundaries_and_date_grain():
    frame = pd.DataFrame({"amount": [10, 20], "currency": ["EUR", "USD"],
                          "date": pd.to_datetime(["2025-01-01", "2025-01-02"])})
    with pytest.raises(ValueError, match="Confirm compatible"):
        aggregate_metric(frame, "SUM", dataset="finance", measure="amount")
    with pytest.raises(ValueError, match="Group by"):
        aggregate_metric(frame, "SUM", dataset="finance", measure="amount",
                         compatible_units=True, unit_column="currency")
    result = aggregate_metric(frame, "SUM", dataset="finance", measure="amount",
                              dimensions=("date", "currency"), date_grains={"date": "Month"},
                              compatible_units=True, unit_column="currency")
    assert result.frame.date.tolist() == ["2025-01", "2025-01"]
    assert result.frame.value.tolist() == [20, 10]


def test_retail_locale_and_derived_lineage():
    upload = Upload("sales.csv", "Ref;Order;quantity;unit_price;unit_cost;discount\n001;01;1;1.234,50;10,00;0\n".encode(),
                    delimiter="auto", decimal_separator=",", thousands_separator=".")
    sales = run_dataset({"lines": upload}, {"lines": {"Ref": "line_id", "Order": "order_id"}},
                        mode="single", currency="EUR")
    source = sales.dictionaries["lines"]
    assert source.delimiter == ";"
    assert source.columns[0].lineage[1].operation == "header.map"
    fact = sales.dictionaries["analytical_fact"]
    revenue = next(c for c in fact.columns if c.standardized_name == "revenue")
    assert revenue.lineage[0].inputs == ("analytical_fact.quantity", "analytical_fact.unit_price",
                                        "analytical_fact.discount")
    assert str(sales.fact.revenue.iloc[0]) == "1234.50"


def test_generic_streamlit_mode_and_session_isolation(tmp_path):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest

    entry = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(entry)).run()
    app.switch_page("app_pages/generic_upload.py").run()
    assert not app.exception
    assert app.title[0].value == "Generic Data Upload"
    name = "inventory"
    item = load_generic(Upload("inventory.csv", b"SKU,Stock\n001,2\n002,3\n"), name)
    app.session_state["generic_datasets"] = {name: item}
    for page, title in (("generic_quality", "Generic Data Quality"),
                        ("generic_explorer", "Generic Data Explorer"),
                        ("chart_builder", "Dynamic Chart Builder"),
                        ("generic_dictionary", "Generic Data Dictionary"), ("generic_lineage", "Generic Data Lineage")):
        app.switch_page(f"app_pages/{page}.py").run()
        assert not app.exception, (page, app.exception)
        assert app.title[0].value == title
    other = AppTest.from_file(str(entry)).run()
    assert "generic_datasets" not in other.session_state


def test_generic_multiple_worksheets_and_safe_metadata_export():
    from openpyxl import Workbook

    workbook = Workbook()
    inventory = workbook.active
    inventory.title = "Stock"
    inventory.append(["Item Code", "Quantity"])
    inventory.append(["001", 6])
    people = workbook.create_sheet("HR")
    people.append(["Employee Code", "Department"])
    people.append(["002", "Operations"])
    buffer = BytesIO()
    workbook.save(buffer)
    content = buffer.getvalue()
    stocks = load_generic(Upload("workbook.xlsx", content, "Stock"), "stock")
    employees = load_generic(Upload("workbook.xlsx", content, "HR"), "people")
    assert stocks.frame().item_code.tolist() == ["001"]
    assert employees.dictionary.columns[0].source_worksheet == "HR"
    edited = confirm_column(stocks.dictionary, "item_code", description="=1+1")
    exported = load_workbook(BytesIO(export_dictionary(edited, "xlsx")), read_only=True, data_only=False)
    rows = list(exported.active.values)
    assert rows[1][rows[0].index("business_description")] == "'=1+1"
    exported.close()
