"""Assign auditable dispositions and produce typed accepted records."""
import re
from decimal import Decimal
from dataclasses import dataclass, replace

import pandas as pd

from src.ingestion.data_loader import LoadedTable, normalize_header, numeric_token
from src.validation.data_validator import _convert, _missing, validate_tables


@dataclass
class CleanResult:
    """Disjoint partitions with stable source indexes and an audit ledger."""

    accepted: dict[str, pd.DataFrame]
    duplicates: dict[str, pd.DataFrame]
    quarantine: dict[str, pd.DataFrame]
    audit: list[dict]


def clean_tables(tables: dict[str, LoadedTable], rules: dict) -> CleanResult:
    """Normalize, validate and propagate parent exclusions to a fixed point."""
    normalized = {}
    audit = []
    reasons: dict[tuple[str, int], set[str]] = {}
    duplicates = {}
    for name, table in tables.items():
        frame = table.frame.copy()
        headers = [normalize_header(col) for col in frame]
        if "" in headers or len(set(headers)) != len(headers) or "source_ordinal" in headers:
            raise ValueError(f"{name}: ambiguous or reserved normalized header")
        for source_header, mapped, new in zip(table.source_headers, frame.columns, headers):
            if source_header != mapped:
                audit.append(dict(table=name, source_ordinal=None, field=mapped, old_value=source_header,
                                  new_value=mapped, disposition="normalized", rule_ids="header.map"))
            old = mapped
            if old != new:
                audit.append(dict(table=name, source_ordinal=None, field=new, old_value=old,
                                  new_value=new, disposition="normalized", rule_ids="header.normalize"))
        frame.columns = headers
        for col in frame:
            aliases = rules.get(name, {}).get("text_aliases", {}).get(col, {})
            original = frame[col]
            updated = original.map(lambda value: aliases.get(value.strip(), value.strip())
                                   if isinstance(value, str) else value)
            changed = original.map(lambda value: isinstance(value, str)) & original.ne(updated)
            for ordinal in original.index[changed]:
                audit.append(dict(table=name, source_ordinal=ordinal, field=col,
                                  old_value=original.at[ordinal], new_value=updated.at[ordinal],
                                  disposition="normalized", rule_ids="text.normalize"))
            frame[col] = updated
        normalized[name] = replace(table, frame=frame)
        duplicates[name] = set(table.frame.index[table.frame.duplicated()])
    local_rules = {name: {k: v for k, v in rule.items() if k != "foreign_keys"}
                   for name, rule in rules.items()}
    local = validate_tables(normalized, local_rules)
    for issue in local.issues:
        name, ordinal, rule = issue["table"], issue["source_ordinal"], issue["rule_id"]
        if issue["severity"] == "ERROR":
            if ordinal is None:
                raise ValueError(f"{name}: {rule}: {issue['description']}")
            reasons.setdefault((name, ordinal), set()).add(rule)
        if rule == "duplicate.exact":
            duplicates[name].add(ordinal)

    def eligible() -> dict[str, LoadedTable]:
        return {name: replace(table, frame=table.frame.loc[
            [i for i in table.frame.index if i not in duplicates[name] and (name, i) not in reasons]])
                for name, table in normalized.items()}

    while True:
        candidates = eligible()
        checks = validate_tables(candidates, rules)
        errors = [i for i in checks.issues if i["severity"] == "ERROR"]
        if not errors:
            break
        for issue in errors:
            name, ordinal, rule = issue["table"], issue["source_ordinal"], issue["rule_id"]
            if ordinal is None:
                raise ValueError(f"{name}: {rule}: {issue['description']}")
            reasons.setdefault((name, ordinal), set()).add(rule)

    accepted, removed, quarantined = {}, {}, {}
    for name, table in tables.items():
        frame = candidates[name].frame.copy()
        for col, kind in table.source.types.items():
            if col not in frame:
                continue
            original = frame[col]
            domain = rules.get(name, {}).get("domains", {}).get(col, {})
            inputs = original.mask(_missing(original))
            if kind in {"integer", "decimal"}:
                inputs = inputs.map(lambda value: numeric_token(value, table.source))
            values, _ = _convert(inputs, kind, domain.get("format", "%Y-%m-%d"))
            if kind == "decimal":
                values = inputs.map(lambda value: Decimal(str(value)) if not pd.isna(value)
                                      and str(value).strip() else None)
            dtype = {"string": "string", "integer": "Int64"}.get(kind)
            if dtype:
                values = values.astype(dtype)
            for ordinal, value in values.items():
                old = original.at[ordinal]
                if pd.isna(value):
                    if pd.isna(old):
                        continue
                elif type(old) is type(value) and old == value:
                    continue
                audit.append(dict(table=name, source_ordinal=ordinal, field=col, old_value=old,
                                  new_value=value, disposition="accepted", rule_ids="type.convert"))
            frame[col] = values
        accepted[name] = frame
        bad = [i for i in table.frame.index if (name, i) in reasons]
        copies = [i for i in table.frame.index if i in duplicates[name] and (name, i) not in reasons]
        removed[name], quarantined[name] = table.frame.loc[copies].copy(), table.frame.loc[bad].copy()
        for ordinal in bad + copies:
            codes = reasons.get((name, ordinal), set()) | (
                {"duplicate.exact"} if ordinal in duplicates[name] else set())
            audit.append(dict(table=name, source_ordinal=ordinal, field=None, old_value=None,
                              new_value=None, disposition="quarantine" if ordinal in quarantined[name].index
                              else "duplicate", rule_ids=";".join(sorted(codes))))
        if len(table.frame) != len(frame) + len(bad) + len(copies):
            raise ValueError(f"{name}: record partition does not reconcile")
    return CleanResult(accepted, removed, quarantined, audit)
