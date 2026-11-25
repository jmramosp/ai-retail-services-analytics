from pathlib import Path

import pytest

from src.config import Source
from src.ingestion.data_loader import load_table
from src.validation.data_validator import validate_tables


def table(tmp_path: Path, name: str, csv: str, types=None):
    path = tmp_path / f"{name}.csv"
    path.write_text(csv, encoding="utf-8")
    return load_table(Source(name, path, "record", types=types or {}, primary_key=("id",)))


def test_distinguishes_duplicates_and_key_conflicts(tmp_path):
    src = table(tmp_path, "lines", "id,price\na,2\na,2\nb,3\nb,4\n")
    before = src.frame.copy(deep=True)
    result = validate_tables({"lines": src}, {})
    found = {check["rule_id"]: check["failed"] for check in result.checks}
    assert found["duplicate.exact"] == 1
    assert found["primary_key.repeated"] == 4
    assert found["primary_key.conflict"] == 2
    assert src.frame.equals(before)


@pytest.mark.parametrize("parent_csv, status, failed", [
    ("id\n001\n", "failed", 1),
    ("id\n001\n001\n", "blocked", 0),
])
def test_foreign_key_uses_unique_parents(tmp_path, parent_csv, status, failed):
    child = table(tmp_path, "lines", "id,order\na,001\nb,002\nc,\n")
    parent = table(tmp_path, "orders", parent_csv)
    rules = {"lines": {"foreign_keys": [{"id": "orders", "columns": ["order"],
              "parent": "orders", "parent_columns": ["id"], "nullable": True}]}}
    result = validate_tables({"lines": child, "orders": parent}, rules)
    check = next(c for c in result.checks if c["rule_id"] == "foreign_key.orders")
    assert (check["status"], check["failed"]) == (status, failed)
    if status == "blocked":
        assert result.summary()["score"] is None
    else:
        assert check["eligible"] == 2
        assert next(i for i in result.issues if i["rule_id"] == check["rule_id"])["source_ordinal"] == 2


def test_required_type_date_and_domain_checks(tmp_path):
    src = table(tmp_path, "lines", "id,quantity,discount,date\na,1,0,2024-02-29\nb,-1,1.5,2024-02-30\nc,1.5,inf,2024-2-01\nd,,0.5,2023-01-01\n",
                {"quantity": "integer", "discount": "decimal", "date": "date"})
    rules = {"lines": {"required": ["quantity"], "domains": {
        "quantity": {"min": 1}, "discount": {"min": 0, "max": 1},
        "date": {"min": "2024-01-01"}}}}
    result = validate_tables({"lines": src}, rules)
    found = {check["rule_id"]: check["failed"] for check in result.checks}
    assert found["required.quantity"] == found["type.quantity"] == found["domain.quantity"] == 1
    assert found["type.discount"] == found["domain.discount"] == 1
    assert found["type.date"] == 2
    assert found["domain.date"] == 1
    assert result.summary()["failed"] == 8
    assert result.summary()["score"] == pytest.approx(100 * 26 / 34)
    assert all(c["passed"] + c["failed"] == c["eligible"] for c in result.checks)


def test_missing_required_column_and_empty_table(tmp_path):
    src = table(tmp_path, "lines", "id\n")
    report = validate_tables({"lines": src}, {"lines": {"required": ["amount"]}})
    assert report.summary()["score"] is None
    assert report.summary()["blocked_checks"] == 1
    report = validate_tables({"lines": src}, {})
    assert report.summary()["score"] is None
    assert all(c["status"] == "skipped" for c in report.checks)
