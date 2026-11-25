import json
from pathlib import Path

from src.config import Source
from src.ingestion.data_loader import load_table
from src.profiling.data_profiler import main, profile_table


def test_profile_distinguishes_nulls_repeats_and_duplicate_keys(tmp_path: Path) -> None:
    path = tmp_path / "lines.csv"
    path.write_text("id,price,date\n001,0,2026-01-01\n001,0,2026-01-01\n001,5,2026-01-01\n002,,\n", encoding="utf-8")
    loaded = load_table(Source("lines", path, "line", primary_key=("id",)))
    before = loaded.frame.copy(deep=True)
    profile = profile_table(loaded)
    assert profile["rows"] == 4
    assert profile["exact_repeats"] == 1
    assert profile["key_profile"] == {"missing_rows": 0, "duplicate_rows": 3}
    price = profile["column_profiles"]["price"]
    assert price["missing_count"] == 1
    assert price["distinct_count"] == 2
    assert price["numeric_distribution"]["min"] == 0
    assert profile["column_profiles"]["date"]["candidate_type"] == "date"
    assert loaded.frame.equals(before)


def test_header_only_table_is_profiled(tmp_path: Path) -> None:
    path = tmp_path / "empty.csv"
    path.write_text("id,amount\n", encoding="utf-8")
    report = profile_table(load_table(Source("empty", path, "line", primary_key=("id",))))
    assert report["rows"] == 0
    assert report["column_profiles"]["amount"]["candidate_type"] is None


def test_cli_refuses_to_overwrite_report(tmp_path: Path, monkeypatch) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    source = raw / "rows.csv"
    source.write_text("id\n001\n", encoding="utf-8")
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"tables": [
        {"name": "rows", "path": "raw/rows.csv", "grain": "row"}
    ]}), encoding="utf-8")
    output = tmp_path / "run"
    monkeypatch.setattr("sys.argv", ["profile", "--config", str(config), "--output-dir", str(output)])
    assert main() == 0
    first = (output / "profiling-report.json").read_bytes()
    assert json.loads(first)["tables"][0]["rows"] == 1
    assert main() == 1
    assert (output / "profiling-report.json").read_bytes() == first
