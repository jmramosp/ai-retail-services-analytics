"""Run ingestion, profiling, validation, cleaning, transformation and analytics."""
import argparse
import hashlib
import json
import logging
import tempfile
from decimal import Decimal
from pathlib import Path

import pandas as pd

from src.analytics.kpi_calculator import calculate_kpis
from src.cleaning.data_cleaner import clean_tables
from src.config import load_sources
from src.ingestion.data_loader import load_table, numeric_token
from src.profiling.data_profiler import profile_table
from src.transformation.data_transformer import financial_value, transform_fact
from src.validation.data_validator import CHECK_FIELDS, ISSUE_FIELDS, validate_tables

LOGGER = logging.getLogger(__name__)


def _json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False,
                               default=str) + "\n", encoding="utf-8")


def _reconcile_finance(raw, fact, clean, config):
    name, mapping = config["fact"], config["fields"]
    partitions = {i: disposition for disposition, frame in (
        ("accepted", clean.accepted[name]), ("duplicate", clean.duplicates[name]),
        ("quarantine", clean.quarantine[name])) for i in frame.index}
    totals = {}
    for ordinal, row in raw.iterrows():
        currency = config.get("currency") or row.get(mapping.get("currency"))
        currency = str(currency).strip() if not pd.isna(currency) and currency is not None else None
        scope = totals.setdefault(currency or "<unavailable>", {})
        disposition = partitions[ordinal]
        for measure in ("revenue", "cost"):
            aggregate = scope.setdefault(measure, {})
            value = financial_value(row, measure, mapping) if currency else None
            for category in ("input", disposition):
                bucket = aggregate.setdefault(category, {"total": Decimal(0), "calculable": 0, "unavailable": 0})
                if value is None:
                    bucket["unavailable"] += 1
                else:
                    bucket["total"] += value
                    bucket["calculable"] += 1
    if "currency" in fact:
        for currency in fact["currency"].dropna().unique():
            if str(currency).strip():
                totals.setdefault(str(currency), {
                    measure: {"input": {"total": Decimal(0), "calculable": 0, "unavailable": 0}}
                    for measure in ("revenue", "cost")})
    for key, values in totals.items():
        after = fact.loc[fact["currency"].eq(key)] if "currency" in fact else fact.iloc[:0]
        for measure, aggregate in values.items():
            input_total = aggregate["input"]["total"]
            classified = sum((v["total"] for k, v in aggregate.items() if k != "input"), Decimal(0))
            if input_total != classified:
                raise ValueError("Financial dispositions do not reconcile")
            present = after[measure].dropna()
            after_total = sum(present, Decimal(0))
            aggregate["processed"] = {"total": after_total,
                                      "calculable": len(present), "unavailable": len(after) - len(present)}
            aggregate["normalization_delta"] = after_total - aggregate.get("accepted", {"total": 0})["total"]
    return totals


def run_pipeline(config_path: Path, output_dir: Path) -> dict:
    """Execute an isolated run and publish completed artifacts as one directory."""
    sources = load_sources(config_path)
    config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    analytics = config["analytics"]
    output = output_dir.resolve()
    reference = (config_path.parent / analytics["reference"]).resolve() if analytics.get("reference") else None
    paths = [source.path for source in sources] + ([reference] if reference else [])
    if any(output == p.parent or p.parent in output.parents for p in paths):
        raise ValueError("Output directory must be outside source directories")
    if output.exists():
        raise FileExistsError(output)
    reference_before = hashlib.sha256(reference.read_bytes()).hexdigest() if reference else None
    tables = {source.name: load_table(source) for source in sources}
    profile = {"tables": [profile_table(table) for table in tables.values()]}
    quality = validate_tables(tables, config["quality"])
    cleaned = clean_tables(tables, config["quality"])
    fact = transform_fact(cleaned.accepted, analytics)
    kpis = []
    for groups in [[], *analytics.get("groupings", [])]:
        kpis.extend(calculate_kpis(fact, group_by=tuple(groups), source=analytics["fact"],
                                  order_keys=tuple(analytics.get("order_keys", ["order_id"]))))
    for i, metric in enumerate(kpis, 1):
        metric["evidence_id"] = f"KPI-{i:04d}"
    counts = {name: {"input": len(table.frame), "accepted": len(cleaned.accepted[name]),
                     "duplicates": len(cleaned.duplicates[name]), "quarantine": len(cleaned.quarantine[name])}
              for name, table in tables.items()}
    raw_table = tables[analytics["fact"]]
    raw = raw_table.frame
    if raw_table.source.decimal_separator != "." or raw_table.source.thousands_separator is not None:
        raw = raw.copy()
        for field in ("quantity", "unit_price", "unit_cost", "discount"):
            column = analytics["fields"].get(field)
            if column in raw:
                raw[column] = raw[column].map(lambda value: numeric_token(value, raw_table.source))
    reconciliation = {"record_counts": counts,
                      "financial_by_currency": _reconcile_finance(raw, fact, cleaned, analytics),
                      "financial_basis": "Diagnostic raw values include computable signed quantities and duplicates. "
                      "Invalid discounts and missing financial inputs are excluded from the affected measure."}
    if reference:
        keys = list(tables[analytics["fact"]].source.primary_key)
        baseline = pd.read_csv(reference, dtype=str, keep_default_na=False)
        if not keys or baseline.duplicated(keys).any() or baseline[keys].eq("").any(axis=None):
            raise ValueError("Reference fixture must have a complete, unique primary key")
        accepted = cleaned.accepted[analytics["fact"]]
        canonical = set(accepted[keys].astype(str).itertuples(index=False, name=None))
        fixture = set(baseline[keys].itertuples(index=False, name=None))
        values = list(analytics["fields"][field] for field in ("quantity", "unit_price", "unit_cost", "discount"))
        aligned = accepted.set_index(keys)[values].join(
            baseline.set_index(keys)[values], how="inner", rsuffix="_fixture", validate="one_to_one")
        mismatches = sum(not all(Decimal(str(row[col])) == Decimal(str(row[col + "_fixture"]))
                                 for col in values) for _, row in aligned.iterrows())
        reconciliation["reference"] = {"fixture_rows": len(baseline), "accepted_not_in_fixture": len(canonical - fixture),
                                       "fixture_not_accepted": len(fixture - canonical),
                                       "financial_input_mismatch_rows": mismatches}
        if canonical - fixture or mismatches:
            raise ValueError("Accepted rows disagree with reference fixture")
    for table in tables.values():
        if hashlib.sha256(table.source.path.read_bytes()).hexdigest() != table.sha256:
            raise ValueError(f"Source changed during the run: {table.source.name}")
    if reference and hashlib.sha256(reference.read_bytes()).hexdigest() != reference_before:
        raise ValueError("Reference fixture changed during the run")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".pipeline-", dir=output.parent) as temp:
        stage = Path(temp) / "artifacts"
        stage.mkdir()
        _json(stage / "profiling-report.json", profile)
        _json(stage / "quality-summary.json", {**quality.summary(), "tables": counts})
        _json(stage / "reconciliation.json", reconciliation)
        pd.DataFrame(quality.checks, columns=CHECK_FIELDS).to_csv(stage / "quality-checks.csv", index=False)
        pd.DataFrame(quality.issues, columns=ISSUE_FIELDS, dtype=object).to_csv(stage / "quality-issues.csv", index=False)
        pd.DataFrame(cleaned.audit, columns=["table", "source_ordinal", "field", "old_value", "new_value",
                                            "disposition", "rule_ids"], dtype=object).to_csv(
                                                stage / "transformations.csv", index=False)
        for dirname, frames in (("accepted", cleaned.accepted), ("duplicates", cleaned.duplicates),
                                 ("quarantine", cleaned.quarantine)):
            folder = stage / dirname
            folder.mkdir()
            for name, frame in frames.items():
                if not name or not all(c.isalnum() or c in "_-" for c in name):
                    raise ValueError(f"Invalid artifact table name: {name}")
                frame.to_csv(folder / f"{name}.csv")
        fact.to_csv(stage / "analytical-fact.csv")
        pd.DataFrame(kpis, dtype=object).to_csv(stage / "kpis.csv", index=False)
        (stage / "pipeline.log").write_text(
            "Ingestion, profiling, validation, cleaning, transformation and analytics completed.\n"
            + "".join(f"{name}: {count}\n" for name, count in counts.items()), encoding="utf-8")
        manifest = {"contract_version": "1.0", "run_id": output.name, "skill": "python-pipeline",
                    "status": "complete", "sources": {name: {
                        "path": source.source.path.name, "sha256": source.sha256, "sheet": source.source.sheet}
                        for name, source in tables.items()},
                    "reference_sha256": reference_before, "configuration": config,
                    "artifacts": sorted([p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file()]
                                        + ["manifest.json"])}
        _json(stage / "manifest.json", manifest)
        if output.exists():
            raise FileExistsError(output)
        stage.rename(output)
    return reconciliation


def main() -> int:
    """Run the configured local pipeline."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        run_pipeline(args.config, args.output_dir)
    except (ValueError, OSError, KeyError, TypeError, ArithmeticError) as exc:
        LOGGER.error("Pipeline blocked: %s", exc)
        return 1
    LOGGER.info("Pipeline completed: %s", args.output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
