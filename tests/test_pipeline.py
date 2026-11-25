from decimal import Decimal

import pandas as pd
import pytest

from src.analytics.kpi_calculator import calculate_kpis
from src.cleaning.data_cleaner import clean_tables
from src.config import Source
from src.ingestion.data_loader import load_table
from src.pipeline import run_pipeline
from src.transformation.data_transformer import join_dimensions




def _source(tmp_path, name, content, **kwargs):
    path = tmp_path / f"{name}.csv"
    path.write_text(content, encoding="utf-8")
    return load_table(Source(name, path, "row", primary_key=("id",), **kwargs))


def test_cleaning_propagates_rejected_parents(tmp_path):
    parent = _source(tmp_path, "parents", "id,value\n001,2\n002,-3\n001,2\n",
                     types={"id": "string", "value": "integer"})
    child = _source(tmp_path, "children", "id,parent\na,001\nb,002\nc,999\n")
    rules = {"parents": {"domains": {"value": {"min": 0}}}, "children": {"foreign_keys": [
        {"id": "parent", "columns": ["parent"], "parent": "parents", "parent_columns": ["id"]}
    ]}}
    result = clean_tables({"parents": parent, "children": child}, rules)
    assert result.accepted["parents"]["id"].tolist() == ["001"]
    assert str(result.accepted["parents"]["value"].dtype) == "Int64"
    assert result.duplicates["parents"].index.tolist() == [3]
    assert result.quarantine["parents"].index.tolist() == [2]
    assert result.quarantine["children"].index.tolist() == [2, 3]


def test_normalization_preserves_original_and_quarantines_conflicts(tmp_path):
    table = _source(tmp_path, "items", "id,Item Type\na, Product \na,Service\nb,goods\n")
    result = clean_tables({"items": table}, {"items": {"text_aliases": {"item_type": {"goods": "Product"}}}})
    assert result.accepted["items"]["item_type"].tolist() == ["Product"]
    assert result.quarantine["items"]["Item Type"].tolist() == [" Product ", "Service"]
    assert {entry["rule_ids"] for entry in result.audit} >= {
        "header.normalize", "text.normalize", "primary_key.conflict"}


def test_join_rejects_multiple_parents():
    fact = pd.DataFrame({"id": [1]})
    parents = pd.DataFrame({"id": [1, 1], "label": ["a", "b"]})
    with pytest.raises(pd.errors.MergeError):
        join_dimensions(fact, {"parents": parents}, [{"table": "parents", "keys": ["id"], "fields": ["label"]}])


def test_kpis_use_distinct_orders_and_separate_currencies():
    frame = pd.DataFrame({"currency": ["EUR", "EUR", "EUR", "GBP"],
                          "order_id": ["001", "001", "002", "003"],
                          "item_type": ["Product", "Service", "Product", "Product"],
                          "revenue": list(map(Decimal, ["10", "4", "6", "100"])),
                          "cost": list(map(Decimal, ["3", "1", "3", "30"]))})
    metrics = {(r["currency"], r["metric_id"]): r["value"] for r in calculate_kpis(frame)}
    assert metrics["EUR", "revenue"] == 20
    assert metrics["GBP", "revenue"] == 100
    assert metrics["EUR", "average_order_value"] == 10
    assert metrics["EUR", "gross_margin"] == Decimal("0.65")
    assert metrics["EUR", "service_attachment_rate"] == Decimal("0.5")
    filtered = calculate_kpis(frame, filters={"item_type": "Product"})
    assert all(r["status"] == "unavailable" for r in filtered if r["metric_id"] == "service_attachment_rate")


def test_empty_and_unknown_currency_have_unavailable_financial_kpis():
    for frame in (pd.DataFrame(), pd.DataFrame({"currency": [None], "revenue": [Decimal("10")]})):
        rows = calculate_kpis(frame)
        assert next(row for row in rows if row["metric_id"] == "revenue")["status"] == "unavailable"
    zero = pd.DataFrame({"currency": ["EUR"], "revenue": [Decimal(0)], "cost": [Decimal(0)]})
    assert next(r for r in calculate_kpis(zero) if r["metric_id"] == "gross_margin")["value"] is None


def test_pipeline_repeats_artifacts_without_modifying_originals(tmp_path):
    import json
    config = tmp_path / "config.json"
    source_dir = tmp_path / "raw"
    source_dir.mkdir()
    source = source_dir / "sales.csv"
    original = b"id,order_id,qty,price,unit_cost,discount\na,1,2,10,3,0.1\na,1,2,10,3,0.1\nb,2,1,,2,0\n"
    source.write_bytes(original)
    config.write_text(json.dumps({
        "tables": [{"name": "sales", "path": "raw/sales.csv", "grain": "line", "primary_key": ["id"],
                    "types": {"qty": "integer", "price": "decimal", "unit_cost": "decimal",
                              "discount": "decimal"}}],
        "quality": {"sales": {"required": ["price"]}},
        "analytics": {"fact": "sales", "currency": "EUR", "fields": {
            "quantity": "qty", "unit_price": "price", "unit_cost": "unit_cost", "discount": "discount"}}
    }), encoding="utf-8")
    first, second = tmp_path / "a", tmp_path / "b"
    result = run_pipeline(config, first)
    assert result["record_counts"]["sales"] == {"input": 3, "accepted": 1, "duplicates": 1, "quarantine": 1}
    assert result["financial_by_currency"]["EUR"]["revenue"]["processed"]["total"] == 18
    assert run_pipeline(config, second) == result
    for path in first.rglob("*"):
        if path.is_file() and path.name != "manifest.json":
            assert (second / path.relative_to(first)).read_bytes() == path.read_bytes()
    assert source.read_bytes() == original
    with pytest.raises(FileExistsError):
        run_pipeline(config, first)
