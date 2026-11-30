"""Evaluate declared quality rules without modifying loaded tables."""
import argparse
import json
import logging
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import load_sources
from src.ingestion.data_loader import LoadedTable, load_table, numeric_token


@dataclass
class QualityReport:
    """Check outcomes and source-level findings."""

    checks: list[dict] = field(default_factory=list)
    issues: list[dict] = field(default_factory=list)

    def record(self, table, rule_id, columns, severity, action, failed=None,
               *, score=False, reason=None, file_failure=False):
        """Record an evaluated or blocked check and expand failed ordinals."""
        frame = table.frame
        eligible = len(failed) if failed is not None else 0
        failures = int(failed.sum()) if failed is not None else int(file_failure)
        status = "blocked" if reason else "failed" if failures else "passed" if eligible else "skipped"
        self.checks.append(dict(table=table.source.name, rule_id=rule_id, severity=severity,
                                status=status, eligible=eligible, passed=eligible - failures
                                if failed is not None else 0, failed=failures if failed is not None
                                else 0, score_eligible=score, reason=reason or (action if file_failure else "")))
        if failed is None and not (reason or file_failure):
            return
        ordinals = failed.index[failed] if failed is not None else [None]
        for ordinal in ordinals:
            row = frame.loc[ordinal] if ordinal is not None else None
            keys = dict.fromkeys(table.source.primary_key)
            self.issues.append(dict(
                table=table.source.name, sheet=table.source.sheet, source_ordinal=ordinal,
                record_id=json.dumps({k: row[k] for k in keys if k in row}, default=str)
                if row is not None else "",
                rule_id=rule_id, severity=severity, affected_fields=",".join(columns),
                original_value=json.dumps({k: row[k] for k in columns if k in row}, default=str)
                if row is not None else "",
                description=reason or rule_id, recommended_action=action,
            ))

    def summary(self) -> dict:
        """Compute the row-check score and its coverage."""
        scored = [c for c in self.checks if c["score_eligible"]]
        eligible = sum(c["eligible"] for c in scored)
        passed = sum(c["passed"] for c in scored)
        blocked = any(c["status"] == "blocked" for c in scored)
        return dict(score=None if blocked or not eligible else 100 * passed / eligible,
                    eligible=eligible, passed=passed, failed=eligible - passed,
                    blocked_checks=sum(c["status"] == "blocked" for c in self.checks),
                    skipped_checks=sum(c["status"] == "skipped" for c in self.checks),
                    affected_rows=len({(i["table"], i["source_ordinal"]) for i in self.issues
                                       if i["source_ordinal"] is not None}),
                    issues_by_severity={s: sum(i["severity"] == s for i in self.issues)
                                        for s in ("ERROR", "WARNING", "INFO")})


def _missing(column: pd.Series) -> pd.Series:
    return column.isna() | column.map(lambda v: isinstance(v, str) and not v.strip()).astype(bool)


def _convert(values: pd.Series, kind: str, date_format: str) -> tuple[pd.Series, pd.Series]:
    if kind == "string":
        return values, values.map(lambda v: isinstance(v, str)).astype(bool)
    if kind in {"decimal", "integer"}:
        numbers = pd.to_numeric(values, errors="coerce")
        valid = np.isfinite(numbers) & ~values.map(lambda v: isinstance(v, (bool, np.bool_))).astype(bool)
        if kind == "integer":
            valid &= numbers.mod(1).eq(0)
        return numbers, valid
    if kind == "date":
        dates = pd.to_datetime(values, format=date_format, errors="coerce")
        original = values.map(lambda value: value.strftime(date_format) if isinstance(value, date) else str(value))
        valid = dates.notna() & dates.dt.strftime(date_format).eq(original)
        return dates, valid
    raise ValueError(f"Unsupported declared type: {kind}")


def _validate_fields(table: LoadedTable, rules: dict, report: QualityReport) -> None:
    frame = table.frame
    required = set(rules.get("required", ()))
    domains = rules.get("domains", {})
    for name in sorted(required | table.source.types.keys() | domains.keys()):
        exists = name in frame
        if name in required:
            report.record(table, f"required.{name}", [name], "ERROR", "Supply the required field",
                          _missing(frame[name]) if exists else None, score=True,
                          reason=None if exists else "Required column absent")
        if not exists:
            if name in table.source.types or name in domains:
                report.record(table, f"type_or_domain.{name}", [name], "ERROR",
                              "Supply the column or revise the schema",
                              score=name in required or name in domains,
                              reason="Column absent")
            continue
        values = frame.loc[~_missing(frame[name]), name]
        domain = domains.get(name, {})
        date_format = domain.get("format", "%Y-%m-%d")
        kind = table.source.types.get(name, "string")
        inputs = values.map(lambda value: numeric_token(value, table.source)) if kind in {"integer", "decimal"} else values
        converted, valid = _convert(inputs, kind, date_format)
        if name in table.source.types:
            report.record(table, f"type.{name}", [name], "ERROR", "Review the original value",
                          ~valid, score=True)
        values = converted.loc[valid]
        invalid = pd.Series(False, index=values.index)
        for limit, comparison in (("min", values.lt), ("max", values.gt)):
            if limit in domain:
                boundary = pd.Timestamp(domain[limit]) if kind == "date" else domain[limit]
                invalid |= comparison(boundary)
        if "allowed" in domain:
            invalid |= ~values.isin(domain["allowed"])
        if {"min", "max", "allowed"} & domain.keys():
            report.record(table, f"domain.{name}", [name], "ERROR",
                          "Check the configured range or category", invalid, score=True)


def _validate_keys(table: LoadedTable, report: QualityReport) -> None:
    frame = table.frame
    report.record(table, "duplicate.exact", list(frame), "WARNING",
                  "Review repeated copies and retain the first occurrence",
                  frame.duplicated(), score=True)
    keys = list(table.source.primary_key)
    if not keys:
        return
    if not set(keys).issubset(frame):
        report.record(table, "primary_key", keys, "ERROR", "Supply the primary key",
                      score=True, reason="Primary key column absent")
        return
    missing = frame[keys].apply(_missing).any(axis=1)
    report.record(table, "primary_key.null", keys, "ERROR", "Supply a key", missing, score=True)
    keyed = frame.loc[~missing]
    repeated = keyed.duplicated(subset=keys, keep=False)
    report.record(table, "primary_key.repeated", keys, "INFO",
                  "Inspect all members of the repeated key group", repeated)
    unique_rows = keyed.drop_duplicates()
    conflict_keys = unique_rows.loc[unique_rows.duplicated(subset=keys, keep=False), keys]
    conflicting = pd.MultiIndex.from_frame(keyed[keys]).isin(pd.MultiIndex.from_frame(conflict_keys))
    report.record(table, "primary_key.conflict", keys, "ERROR",
                  "Review conflicting records as a group", pd.Series(conflicting, index=keyed.index),
                  score=True)


def _validate_foreign_key(table: LoadedTable, tables: dict, rule: dict, report: QualityReport) -> None:
    columns = rule["columns"]
    target_columns = rule["parent_columns"]
    parent = tables.get(rule["parent"])
    action = "Review the foreign key and its matching parent"
    rule_id = f"foreign_key.{rule['id']}"
    if not columns or len(columns) != len(target_columns):
        raise ValueError(f"{rule_id}: unmatched key arity")
    if not set(columns).issubset(table.frame) or parent is None or not set(target_columns).issubset(parent.frame):
        report.record(table, rule_id, columns, "ERROR", action, score=True,
                      reason="Child columns or parent table/key absent")
        return
    target = parent.frame[target_columns]
    if target.apply(_missing).any(axis=None) or target.duplicated().any():
        report.record(table, rule_id, columns, "ERROR", action, score=True,
                      reason="Parent key contains nulls or duplicates")
        return
    child = table.frame[columns]
    missing = child.apply(_missing).any(axis=1)
    if not rule.get("nullable", False):
        report.record(table, rule_id + ".null", columns, "ERROR", action, missing, score=True)
    eligible = child.loc[~missing]
    matched = pd.MultiIndex.from_frame(eligible).isin(pd.MultiIndex.from_frame(target))
    report.record(table, rule_id, columns, "ERROR", action,
                  pd.Series(~matched, index=eligible.index), score=True)


def validate_tables(tables: dict[str, LoadedTable], rules: dict) -> QualityReport:
    """Apply configured field, key and relationship checks."""
    if set(rules) - tables.keys():
        raise ValueError("Quality configuration references an unknown table")
    report = QualityReport()
    for name, table in tables.items():
        config = rules.get(name, {})
        _validate_fields(table, config, report)
        _validate_keys(table, report)
        for relationship in config.get("foreign_keys", ()):
            _validate_foreign_key(table, tables, relationship, report)
    return report


CHECK_FIELDS = ("table", "rule_id", "severity", "status", "eligible", "passed", "failed",
                "score_eligible", "reason")
ISSUE_FIELDS = ("table", "sheet", "source_ordinal", "record_id", "rule_id", "severity",
                "affected_fields", "original_value", "description", "recommended_action")


def main() -> int:
    """Load configured tables and write a new quality report directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        sources = load_sources(args.config)
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))["quality"]
        output = args.output_dir.resolve()
        protected = [source.path.parent for source in sources]
        if any(output == path or path in output.parents for path in protected):
            raise ValueError("The output directory must be outside all source directories")
        tables = {source.name: load_table(source) for source in sources}
        report = validate_tables(tables, config)
        summary = report.summary()
        summary["tables"] = {name: {"rows": len(table.frame), "sha256": table.sha256,
                                    "declared_types": table.source.types}
                             for name, table in tables.items()}
        output.mkdir(parents=True, exist_ok=False)
        pd.DataFrame(report.checks, columns=CHECK_FIELDS).to_csv(output / "quality-checks.csv", index=False)
        pd.DataFrame(report.issues, columns=ISSUE_FIELDS, dtype=object).to_csv(
            output / "quality-issues.csv", index=False)
        (output / "quality-summary.json").write_text(json.dumps(summary, indent=2) + "\n",
                                                     encoding="utf-8")
    except (ValueError, OSError, KeyError, TypeError) as exc:
        logging.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
