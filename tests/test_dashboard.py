import json
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")

from openpyxl import Workbook
from streamlit.testing.v1 import AppTest

from components.dashboard_ui import chart_data
from services.dashboard_data import Upload, filter_fact, metrics, preview, run_dataset, worksheet_names

ROOT = Path(__file__).resolve().parents[1]
CSV = (b"Line,Order,quantity,unit_price,unit_cost,discount,currency,country,order_date\n"
       b"001,01,2,10,3,0.1,EUR,France,2025-01-01\n"
       b"002,02,1,7,2,0,GBP,Spain,2025-02-01\n")
ALIASES = {"lines": {"Line": "line_id", "Order": "order_id"}}


@pytest.fixture(scope="module")
def data():
    return run_dataset({"lines": Upload("sales.csv", CSV)}, ALIASES, mode="single")


def test_uploaded_csv_matches_pipeline_artifacts_and_chart(data):
    assert data.fact.line_id.tolist() == ["001", "002"]
    assert data.reconciliation["record_counts"]["lines"]["accepted"] == 2
    selected = filter_fact(data.fact, {"country": ["France"]})
    kpis = metrics(selected)
    assert kpis.loc[kpis.metric_id.eq("revenue"), "value"].tolist() == [Decimal("18")]
    chart = chart_data(selected, "country", "revenue")
    assert chart.plot_value.tolist() == [18]
    assert chart.currency.tolist() == ["EUR"]
    assert set(metrics(data.fact).currency) == {"EUR", "GBP"}
    assert filter_fact(data.fact, {"country": ["Other"]}).empty


def test_excel_upload_keeps_selected_worksheet():
    workbook = Workbook()
    sheet = workbook.create_sheet("Sales")
    sheet.append(["line_id", "order_id", "quantity", "unit_price", "discount"])
    sheet.append(["001", "003", 1, 25, 0])
    buffer = BytesIO()
    workbook.save(buffer)
    upload = Upload("sales.xlsx", buffer.getvalue(), "Sales")
    assert worksheet_names(upload) == ["Sheet", "Sales"]
    assert preview(upload)[0].iloc[0]["line_id"] == "001"
    dataset = run_dataset({"lines": upload}, mode="single", currency="EUR")
    result = metrics(dataset.fact)
    assert result.loc[result.metric_id.eq("revenue"), "value"].tolist() == [Decimal(25)]
    assert result.loc[result.metric_id.eq("cost"), "status"].tolist() == ["unavailable"]


def test_invalid_file_and_required_fields():
    with pytest.raises(ValueError, match="CSV or XLSX"):
        preview(Upload("bad.txt", b"data"))
    with pytest.raises(ValueError, match="missing required fields"):
        run_dataset({"lines": Upload("bad.csv", b"line_id\n01\n")}, mode="single")


def test_home_session_isolation_and_replacement(data):
    first = AppTest.from_file(str(ROOT / "app.py")).run()
    second = AppTest.from_file(str(ROOT / "app.py")).run()
    assert not first.exception and not second.exception
    assert first.title[0].value == "Retail & Services Analytics"
    with patch("app_pages.dashboard.run_dataset", return_value=data):
        first.button[0].click().run()
    assert not first.exception
    assert first.session_state["dataset"] is data
    assert "dataset" not in second.session_state
    assert next(button for button in first.button if button.label == "Use sample data").disabled
    with patch("app_pages.dashboard.run_dataset", side_effect=ValueError("bad sample")):
        first.checkbox[0].check().run()
        next(button for button in first.button if button.label == "Use sample data").click().run()
    assert first.error and first.session_state["dataset"] is data


def test_sample_and_all_registered_pages():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90).run()
    app.button[0].click().run()
    assert not app.exception
    dataset = app.session_state["dataset"]
    assert len(dataset.fact) == 49729
    assert dataset.reconciliation["record_counts"]["sales_lines_raw"]["quarantine"] == 400
    pages = {"upload": "Data Upload", "quality": "Data Quality", "executive": "Executive Dashboard",
             "sales": "Sales Performance", "profitability": "Profitability", "explorer": "Data Explorer"}
    for page, title in pages.items():
        app.switch_page(f"app_pages/{page}.py").run()
        assert not app.exception, (page, app.exception)
        assert app.title[0].value == title
    app.switch_page("app_pages/executive.py").run()
    country = next(widget for widget in app.multiselect if widget.label == "Country")
    country.select("Germany").run()
    assert not app.exception
    assert 0 < len(app.session_state["analysis_scope"][0]) < len(dataset.fact)
    next(button for button in app.button if button.label == "Reset filters").click().run()
    assert not app.exception
    assert len(app.session_state["analysis_scope"][0]) == len(dataset.fact)


def test_related_upload_checks_references_and_uses_declared_currency():
    sources = {
        "dim_store": b"store_id,country,store_name,market_currency\nS,France,Store,EUR\n",
        "dim_item": b"item_id,item_type,category,item_name,list_price_eur,unit_cost_eur\nI,Product,Home,Item,12,4\n",
        "orders": b"order_id,order_date,store_id,channel,customer_segment\nO,2025-01-01,S,Online,Consumer\n",
        "sales_lines_raw": b"line_id,order_id,item_id,quantity,unit_price_eur,unit_cost_eur,discount_rate\nL,O,I,2,12,4,0\nX,O,unknown,1,10,4,0\n",
    }
    uploads = {name: Upload(f"{name}.csv", value) for name, value in sources.items()}
    result = run_dataset(uploads, mode="related", currency="GBP")
    assert result.fact.currency.tolist() == ["GBP"]
    assert result.fact.revenue.tolist() == [Decimal("24")]
    assert result.reconciliation["record_counts"]["sales_lines_raw"]["quarantine"] == 1
    assert b"foreign_key.item" in result.reports["quality-issues.csv"]

def test_executive_dashboard_shares_scope_and_keeps_currencies_separate(data):
    app = AppTest.from_file(str(ROOT / "app.py")).run()
    app.session_state["dataset"] = data
    app.switch_page("app_pages/executive.py").run()
    assert not app.exception
    assert app.title[0].value == "Executive Dashboard"
    assert {metric.value for metric in app.metric if metric.label == "Revenue"} == {
        "18.00 EUR", "7.00 GBP",
    }
    next(widget for widget in app.multiselect if widget.label == "Country").select("France").run()
    assert [metric.value for metric in app.metric if metric.label == "Revenue"] == ["18.00 EUR"]
    app.switch_page("app_pages/advanced_settings.py").run()
    assert app.title[0].value == "Advanced Settings"
    assert [page.title for page in app.session_state["navigation"].values()
            if page.visibility == "visible"] == ["Home", "Data Upload", "Executive Dashboard", "Advanced Settings"]
    assert not app.exception
    app.switch_page("app_pages/generic_upload.py").run()
    assert app.title[0].value == "Generic Data Upload"
    assert not any(widget.label == "Country" for widget in app.multiselect)
    app.switch_page("app_pages/data_dictionary.py").run()
    assert app.title[0].value == "Data Dictionary"
    assert app.selectbox[0].value == "lines"
    app.switch_page("app_pages/executive.py").run()
    assert [metric.value for metric in app.metric if metric.label == "Revenue"] == ["18.00 EUR"]
    for name in ("Sales Performance", "Profitability", "Products & Stores", "Time Analysis"):
        next(widget for widget in app.radio if widget.label == "Business view").set_value(name).run()
        assert not app.exception
        assert len(app.session_state["analysis_scope"][0]) == 1
    next(widget for widget in app.selectbox if widget.label == "Period").set_value("Quarter").run()
    assert not app.exception
    spec = json.loads(app.get("plotly_chart")[0].proto.spec)
    assert spec["layout"]["title"]["text"] == "Revenue by period " + chr(183) + " EUR"
    assert spec["data"][0]["x"] == ["2025Q1"]
