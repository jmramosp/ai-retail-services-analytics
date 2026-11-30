"""Generate, confirm and export data dictionaries without a UI dependency."""
import csv
import hashlib
import io
import json
import re
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from pathlib import PureWindowsPath

import pandas as pd
from openpyxl import Workbook

from src.ingestion.data_loader import LoadedTable, normalize_header
from src.profiling.data_profiler import profile_table


@dataclass(frozen=True)
class LineageStep:
    operation: str
    inputs: tuple[str, ...]
    logic: str
    output_type: str | None = None


@dataclass(frozen=True)
class ColumnMetadata:
    dataset_name: str
    original_name: str | None
    standardized_name: str
    position: int
    original_type: str | None
    inferred_type: str | None
    processed_type: str | None
    source_file: str | None
    source_worksheet: str | None
    source_column: str | None
    nullable: bool | None
    null_count: int | None
    null_percentage: float | None
    unique_count: int | None
    duplicate_value_count: int | None
    minimum: object = None
    maximum: object = None
    possible_primary_key: bool = False
    possible_foreign_key: bool | None = None
    key_status: str = "unconfirmed"
    business_description: str = ""
    description_source: str = "unknown"
    confirmed_type: str | None = None
    warnings: tuple[str, ...] = ()
    business_rules: str = ""
    unit: str = ""
    currency: str = ""
    lineage: tuple[LineageStep, ...] = ()


@dataclass(frozen=True)
class DataDictionary:
    dataset_id: str
    dataset_name: str
    source_file: str | None
    file_format: str
    worksheet: str | None
    source_type: str
    rows: int
    encoding: str | None
    delimiter: str | None
    fingerprint: str
    columns: tuple[ColumnMetadata, ...]
    upload_timestamp: str | None = None
    description: str = ""
    source_system: str = "unknown"
    schema_version: str = "1.0"
    notes: tuple[str, ...] = field(default_factory=tuple)


def generate_dictionary(table: LoadedTable, filename: str, *, source_type: str = "upload",
                        processed: pd.DataFrame | None = None,
                        profile: dict | None = None) -> DataDictionary:
    """Reuse profile evidence and record original-to-processed column steps."""
    profile = profile if profile is not None else profile_table(table)
    filename = PureWindowsPath(filename).name
    source = table.source
    columns = []
    for position, (original, name) in enumerate(zip(table.source_headers, table.frame.columns), 1):
        evidence = profile["column_profiles"][name]
        normalized = normalize_header(name)
        final_name = normalized if processed is not None and normalized in processed.columns else name
        final_type = str(processed[final_name].dtype) if processed is not None and final_name in processed else None
        if final_type == "object" and source.types.get(name) == "decimal":
            final_type = "decimal"
        reference = f"{source.name}.{original}"
        steps = [LineageStep("load_table", (reference,), "Read the stored cell from its original file and worksheet.")]
        if name != original:
            steps.append(LineageStep("header.map", (reference,), f"Map the header to {name}."))
        if final_name != name:
            steps.append(LineageStep("header.normalize", (reference,), f"Normalize the header to {final_name}."))
        if final_type is not None and name in source.types:
            steps.append(LineageStep("clean_tables", (reference,), "Convert using declared type and reader settings.", final_type))
        nulls, distinct = evidence["missing_count"], evidence["distinct_count"]
        distribution = evidence["numeric_distribution"] if evidence["candidate_type"] in {"integer", "number"} else None
        cells = table.frame[name]
        observed = sorted({type(value).__name__ for value in cells.dropna() if str(value).strip()})
        key_status = "configured primary key" if name in source.primary_key else "unconfirmed"
        warnings = tuple(message for condition, message in (
            (nulls, "Missing values observed"),
            (evidence.get("mixed_numeric_values"), "Mixed numeric parseability"),
        ) if condition)
        columns.append(ColumnMetadata(
            source.name, original, final_name, position, "/".join(observed) or None,
            evidence["candidate_type"], final_type, filename, source.sheet, original,
            bool(nulls), nulls, 100 * nulls / len(cells) if len(cells) else None,
            distinct, len(cells) - nulls - distinct,
            (distribution or {}).get("min"), (distribution or {}).get("max"),
            possible_primary_key=bool(len(cells) and distinct == len(cells)),
            key_status=key_status, warnings=warnings, lineage=tuple(steps)))
    return DataDictionary(
        hashlib.sha256(f"{table.sha256}:{source.name}:{source.sheet}".encode()).hexdigest(),
        source.name, filename, filename.rsplit(".", 1)[-1].lower(), source.sheet, source_type,
        len(table.frame), profile["parser"].get("encoding"), profile["parser"].get("delimiter"),
        table.sha256, tuple(columns),
        datetime.now(timezone.utc).isoformat() if source_type == "upload" else None,
        notes=table.ingestion_warnings)


def confirm_column(dictionary: DataDictionary, name: str, *, description: str,
                   logical_type: str = "", unit: str = "", currency: str = "",
                   business_rules: str = "", key_status: str | None = None) -> DataDictionary:
    """Record user confirmation without rewriting observed or inferred values."""
    if logical_type not in {"", "text", "integer", "number", "date", "boolean"}:
        raise ValueError("Unknown confirmed type")
    if key_status not in {None, "confirmed primary key", "confirmed foreign key", "unconfirmed"}:
        raise ValueError("Unknown key confirmation")
    if currency and not re.fullmatch(r"[A-Za-z]{3}", currency):
        raise ValueError("Currency must be a three-letter code")
    if not any(column.standardized_name == name for column in dictionary.columns):
        raise ValueError(f"Unknown column: {name}")
    updated = tuple(replace(column, business_description=description.strip(),
                            description_source="user" if description.strip() else "unknown",
                            confirmed_type=logical_type or None, unit=unit.strip(),
                            currency=currency.upper(), business_rules=business_rules.strip(),
                            key_status=key_status or column.key_status)
                    if column.standardized_name == name else column for column in dictionary.columns)
    result = replace(dictionary, columns=updated)
    validate_metadata(result)
    return result


def validate_metadata(dictionary: DataDictionary) -> None:
    names = [c.standardized_name for c in dictionary.columns]
    if (not dictionary.dataset_id or dictionary.rows < 0 or len(set(names)) != len(names)
            or not all(names) or not dictionary.source_system.strip()):
        raise ValueError("Invalid dataset or duplicate dictionary columns")
    for index, column in enumerate(dictionary.columns, 1):
        if column.position != index or column.dataset_name != dictionary.dataset_name:
            raise ValueError("Column positions or dataset identifiers are inconsistent")
        if column.null_count is not None and not 0 <= column.null_count <= dictionary.rows:
            raise ValueError("Null count is outside dataset bounds")
        if any(not step.inputs or not step.operation or not step.logic for step in column.lineage):
            raise ValueError("Lineage steps require explicit inputs, operation and logic")


def export_dictionary(dictionary: DataDictionary, format: str) -> bytes:
    """Export safe tabular metadata or the full structured JSON contract."""
    validate_metadata(dictionary)
    payload = asdict(dictionary)
    columns = payload.pop("columns")
    payload["column_count"] = len(columns)
    if format == "json":
        return json.dumps({**payload, "columns": columns}, indent=2, ensure_ascii=False,
                          allow_nan=False).encode("utf-8")
    flat = []
    for column in columns:
        flat.append({f"dataset_{key}": _cell(value) for key, value in payload.items()} |
                    {key: _cell(value) for key, value in column.items()})
    if not flat:
        raise ValueError("No columns are available for tabular export")
    if format == "csv":
        text = io.StringIO(newline="")
        writer = csv.DictWriter(text, fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)
        return text.getvalue().encode("utf-8-sig")
    if format == "xlsx":
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Data Dictionary"
        sheet.append(list(flat[0]))
        for row in flat:
            sheet.append(list(row.values()))
        target = io.BytesIO()
        workbook.save(target)
        workbook.close()
        return target.getvalue()
    raise ValueError("Use CSV, XLSX or JSON")


def _cell(value: object) -> object:
    if isinstance(value, (list, tuple, dict)):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value
