"""Session-local dashboard adapter for the Phase 3 pipeline."""
import json
from dataclasses import dataclass, field, replace
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pandas as pd
from openpyxl import load_workbook

from src.analytics.kpi_calculator import calculate_kpis
from src.config import Source, load_sources
from src.ingestion.data_loader import load_table
from src.pipeline import run_pipeline
from src.metadata.dictionary import DataDictionary, generate_dictionary
from src.metadata.retail_lineage import fact_dictionary

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "config" / "retail_synthetic.json"
MAX_BYTES = 20 * 1024 * 1024
MAX_BATCH_BYTES = 40 * 1024 * 1024


@dataclass(frozen=True)
class Upload:
    """A validated filename, input bytes and optional Excel sheet."""

    filename: str
    content: bytes
    sheet: str | None = None
    encoding: str = "utf-8-sig"
    delimiter: str = ","
    header_row: int = 1
    decimal_separator: str = "."
    thousands_separator: str | None = None

    def source(self, name: str, path: Path, grain: str) -> Source:
        return Source(name, path, grain, sheet=self.sheet, **self.reader_options())

    def reader_options(self) -> dict:
        return {key: getattr(self, key) for key in ("encoding", "delimiter", "header_row",
                                                    "decimal_separator", "thousands_separator")}

    def suffix(self) -> str:
        extension = Path(self.filename).suffix.lower()
        if extension not in {".csv", ".xlsx"}:
            raise ValueError("Use a CSV or XLSX file.")
        if not self.content or len(self.content) > MAX_BYTES:
            raise ValueError("Each file must contain data and be at most 20 MiB.")
        if extension == ".xlsx":
            with ZipFile(BytesIO(self.content)) as archive:
                if sum(item.file_size for item in archive.infolist()) > 100 * 1024 * 1024:
                    raise ValueError("The expanded XLSX workbook exceeds 100 MiB.")
        return extension


@dataclass
class Dataset:
    """Results held only in the current Streamlit session."""

    name: str
    fact: pd.DataFrame
    tables: dict[str, pd.DataFrame]
    reports: dict[str, bytes]
    profile: dict
    quality: dict
    reconciliation: dict
    dictionaries: dict[str, DataDictionary] = field(default_factory=dict)


def worksheet_names(upload: Upload) -> list[str]:
    """Read an XLSX sheet list without modifying the source."""
    if upload.suffix() != ".xlsx":
        return []
    book = load_workbook(BytesIO(upload.content), read_only=True, data_only=True)
    try:
        return book.sheetnames
    finally:
        book.close()


def preview(upload: Upload) -> tuple[pd.DataFrame, dict]:
    """Return a preview and descriptive profile from the real input reader."""
    from src.profiling.data_profiler import profile_table

    with TemporaryDirectory() as directory:
        path = Path(directory) / ("preview" + upload.suffix())
        path.write_bytes(upload.content)
        table = load_table(upload.source("preview", path, "uploaded row"))
        return table.frame.head(12), profile_table(table)


def catalog() -> dict:
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def _flat_config() -> dict:
    types = {"line_id": "string", "order_id": "string", "quantity": "integer",
             "unit_price": "decimal", "unit_cost": "decimal", "discount": "decimal",
             "currency": "string", "order_date": "date", "item_type": "string",
             "item_id": "string", "category": "string", "country": "string",
             "store_id": "string", "channel": "string"}
    return {"tables": [{"name": "lines", "grain": "one transaction line",
                        "types": types, "primary_key": ["line_id"]}],
            "quality": {"lines": {"required": ["line_id", "order_id"],
                                   "domains": {"quantity": {"min": 1}, "unit_price": {"min": 0},
                                               "unit_cost": {"min": 0}, "discount": {"min": 0, "max": 1},
                                               "item_type": {"allowed": ["Product", "Service"]}}}},
            "analytics": {"fact": "lines", "fields": {name: name for name in
                         ("quantity", "unit_price", "unit_cost", "discount", "currency")}}}


def schema(mode: str) -> dict:
    """Return logical upload slots and their required canonical fields."""
    config = _flat_config() if mode == "single" else catalog()
    return {table["name"]: {"fields": list(table["types"]),
                            "required": config["quality"][table["name"]].get("required", [])}
            for table in config["tables"]}


# Match explicit business labels only. Never infer per-unit prices from totals.
_RETAIL_ALIASES = {
    "line_id": ("line identifier", "transaction line id", "id linea"),
    "order_id": ("order number", "transaction id", "numero pedido"),
    "item_id": ("sku", "product code", "product id", "codigo producto"),
    "order_date": ("transaction date", "fecha venta", "fecha pedido"),
    "store_id": ("store code", "codigo tienda"),
    "quantity": ("units sold", "qty", "cantidad"),
    "unit_price": ("unit price", "price per unit", "precio unitario"),
    "unit_price_eur": ("unit price", "price per unit", "precio unitario"),
    "unit_cost": ("unit cost", "cost per unit", "coste unitario"),
    "unit_cost_eur": ("unit cost", "cost per unit", "coste unitario"),
    "discount": ("discount fraction", "discount rate"),
    "discount_rate": ("discount fraction", "discount rate"),
    "currency": ("transaction currency", "currency code", "moneda transaccion"),
}


def suggest_retail_mapping(headers: list[str], mode: str, table: str) -> tuple[dict, dict]:
    """Return target-to-source defaults and competing source candidates."""
    import unicodedata

    from src.ingestion.data_loader import normalize_header

    def key(value: str) -> str:
        decomposed = unicodedata.normalize("NFKD", value)
        return normalize_header("".join(c for c in decomposed if not unicodedata.combining(c)))

    fields = schema(mode)[table]["fields"]
    suggestions = {target: target for target in fields if target in headers}
    reserved = set(suggestions.values())
    ambiguous = {}
    for target in fields:
        if target in suggestions:
            continue
        aliases = {key(value) for value in (target, *_RETAIL_ALIASES.get(target, ()))}
        candidates = [header for header in headers if header not in reserved and key(header) in aliases]
        if len(candidates) == 1:
            suggestions[target] = candidates[0]
        elif candidates:
            ambiguous[target] = candidates
    used = {}
    for target, header in suggestions.items():
        used.setdefault(header, []).append(target)
    for header, targets in used.items():
        if len(targets) > 1:
            for target in targets:
                del suggestions[target]
                ambiguous[target] = [header]
    return suggestions, ambiguous


def missing_retail_kpi_inputs(columns: list[str], mode: str, currency: str) -> dict[str, list[str]]:
    """List unmapped inputs for established Retail KPIs without scoring data quality."""
    available = set(columns)
    price, cost, discount = (
        ("unit_price", "unit_cost", "discount") if mode == "single"
        else ("unit_price_eur", "unit_cost_eur", "discount_rate")
    )
    if currency.strip():
        available.add("currency")
    revenue = {"quantity", price, discount, "currency"}
    expenses = {"quantity", cost, "currency"}
    requirements = {
        "Revenue": revenue, "Total cost": expenses, "Gross profit": revenue | expenses,
        "Gross margin": revenue | expenses, "Orders": {"order_id"},
        "Average order value": revenue | {"order_id"},
        "Service attachment rate": {"order_id", "item_type"},
    }
    return {metric: sorted(inputs - available) for metric, inputs in requirements.items()
            if inputs - available}


def _read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def run_dataset(uploads: dict[str, Upload] | None = None,
                mappings: dict[str, dict[str, str]] | None = None, *,
                mode: str = "related", currency: str = "") -> Dataset:
    """Run the original pipeline with transient upload files and session results."""
    mappings = mappings or {}
    if mode not in {"related", "single"}:
        raise ValueError("Unknown dataset layout.")
    config = _flat_config() if uploads is not None and mode == "single" else catalog()
    with TemporaryDirectory(prefix="retail-dashboard-") as directory:
        root = Path(directory)
        if uploads is not None and sum(len(file.content) for file in uploads.values()) > MAX_BATCH_BYTES:
            raise ValueError("The combined upload limit is 40 MiB.")
        if uploads is not None:
            config["analytics"].pop("reference", None)
            if mode == "related":
                if not currency.strip():
                    raise ValueError("Declare the transaction currency of the related files.")
                config["analytics"]["currency"] = currency.strip().upper()
        for table in config["tables"]:
            name = table["name"]
            if uploads is None:
                table["path"] = str((CATALOG.parent / table["path"]).resolve())
                continue
            if name not in uploads:
                raise ValueError(f"Upload the {name} table.")
            upload = uploads[name]
            path = root / ("input-" + name + upload.suffix())
            path.write_bytes(upload.content)
            loaded = load_table(upload.source(name, path, table["grain"]))
            aliases = mappings.get(name, {})
            canonical = [aliases.get(column, column) for column in loaded.frame]
            if len(set(canonical)) != len(canonical):
                raise ValueError(f"{name}: overlapping column mappings.")
            missing = set(config["quality"][name]["required"]) - set(canonical)
            if missing:
                raise ValueError(f"{name}: missing required fields: {', '.join(sorted(missing))}.")
            table.update(path=str(path), sheet=upload.sheet, columns=aliases, **upload.reader_options())
            table.update(encoding=loaded.source.encoding, delimiter=loaded.source.delimiter)
            if mode == "single":
                table["types"] = {key: value for key, value in table["types"].items() if key in canonical}
                rules = config["quality"][name]
                rules["domains"] = {key: value for key, value in rules["domains"].items() if key in canonical}
                if "currency" not in canonical and currency.strip():
                    config["analytics"]["currency"] = currency.strip().upper()
                elif "currency" in canonical and currency.strip():
                    raise ValueError("Choose the mapped currency column or a declared currency.")
        if uploads is None:
            config["analytics"]["reference"] = str((CATALOG.parent /
                                               config["analytics"]["reference"]).resolve())
        config_path = root / "catalog.json"
        config_path.write_text(json.dumps(config), encoding="utf-8")
        output = root / "results"
        # Upload files live in a dedicated directory so output is outside every source directory.
        if uploads is not None:
            source_folder = root / "inputs"
            source_folder.mkdir()
            for table in config["tables"]:
                current = Path(table["path"])
                target = source_folder / current.name
                current.rename(target)
                table["path"] = str(target)
            config_path.write_text(json.dumps(config), encoding="utf-8")
        reconciliation = run_pipeline(config_path, output)
        fact = _read_csv(output / "analytical-fact.csv")
        for column in ("revenue", "cost", "gross_profit"):
            fact[column] = fact[column].map(lambda value: Decimal(value) if value else None)
        if "order_date" in fact:
            fact["order_date"] = pd.to_datetime(fact["order_date"], errors="coerce")
        for column in ("currency", "order_id", "item_type"):
            if column in fact:
                fact[column] = fact[column].replace("", None)
        reports = {path.relative_to(output).as_posix(): path.read_bytes()
                   for path in output.rglob("*") if path.is_file()
                   and (path.name.startswith(("quality-", "profiling-")) or path.name in
                        {"reconciliation.json", "transformations.csv", "kpis.csv"} or path.parent.name == "quarantine")}
        profiles = json.loads(reports["profiling-report.json"])
        evidence = {table["name"]: table for table in profiles["tables"]}
        accepted = {path.stem: _read_csv(path) for path in (output / "accepted").glob("*.csv")}
        dictionaries = {}
        for source in load_sources(config_path):
            original = source.path.name if uploads is None else uploads[source.name].filename
            processed = accepted[source.name].copy()
            for column, kind in source.types.items():
                if column not in processed:
                    continue
                dtype = {"string": "string", "integer": "Int64", "decimal": "object"}.get(kind)
                if dtype:
                    processed[column] = processed[column].replace("", None).astype(dtype)
                elif kind == "date":
                    processed[column] = pd.to_datetime(processed[column], errors="coerce")
            dictionaries[source.name] = generate_dictionary(
                load_table(source), original, processed=processed, profile=evidence[source.name],
                source_type="sample" if uploads is None else "upload")
        for name, dictionary in dictionaries.items():
            foreign_fields = {column for rule in config["quality"].get(name, {}).get("foreign_keys", [])
                              for column in rule["columns"]}
            dictionaries[name] = replace(dictionary, columns=tuple(
                replace(column, possible_foreign_key=True, key_status=(
                    "configured foreign key" if column.key_status == "unconfirmed" else column.key_status))
                if column.standardized_name in foreign_fields else column for column in dictionary.columns))
        dictionaries["analytical_fact"] = fact_dictionary(fact, dictionaries, config["analytics"])
        return Dataset("Synthetic retail sample" if uploads is None else "Uploaded data",
                       fact, accepted,
                       reports, profiles,
                       json.loads(reports["quality-summary.json"]), reconciliation, dictionaries)


DIMENSIONS = ("year", "month", "country", "store_id", "category", "item_type", "item_id", "currency")


def available_dimensions(frame: pd.DataFrame) -> dict[str, list[str]]:
    return {name: sorted(str(value) for value in frame[name].dropna().unique() if str(value))
            for name in DIMENSIONS if name in frame}


def filter_fact(frame: pd.DataFrame, selections: dict[str, list[str]],
                dates: tuple | None = None) -> pd.DataFrame:
    """Apply an explicit, reusable filter specification."""
    mask = pd.Series(True, index=frame.index)
    for name, selected in selections.items():
        if name not in DIMENSIONS or name not in frame:
            raise ValueError(f"Unavailable filter: {name}")
        if selected:
            mask &= frame[name].isin(selected)
    if dates and "order_date" in frame:
        mask &= frame["order_date"].between(pd.Timestamp(dates[0]), pd.Timestamp(dates[1]))
    return frame.loc[mask]


def metrics(frame: pd.DataFrame, groups: tuple[str, ...] = (), *,
            basket_scope: bool = True) -> pd.DataFrame:
    """Request metrics from Phase 3 and suppress attachment for partial baskets."""
    records = calculate_kpis(frame, group_by=groups)
    for record in records:
        if record["metric_id"] == "service_attachment_rate" and not basket_scope:
            record.update(value=None, numerator=None, denominator=None, status="unavailable",
                          reason="The active line-level filters can split baskets.")
    return pd.DataFrame(records)


def decode_mapping_profile(content: bytes, mode: str) -> dict:
    """Validate versioned profile fields without reading an input dataset."""
    from src.ingestion.data_loader import DELIMITERS, ENCODINGS

    if len(content) > 128 * 1024:
        raise ValueError("Mapping profile exceeds 128 KiB.")
    try:
        profile = json.loads(content.decode("utf-8-sig"))
        if (set(profile) != {"version", "mode", "currency", "tables"}
                or type(profile["version"]) is not int or profile["version"] != 1
                or profile["mode"] != mode):
            raise ValueError("Choose a version 1 profile for the current Retail layout.")
        allowed = schema(mode)
        currency, tables = profile["currency"], profile["tables"]
        if not isinstance(currency, str) or (currency and (
                len(currency) != 3 or not currency.isascii() or not currency.isalpha())):
            raise ValueError("Invalid transaction currency in profile.")
        if not isinstance(tables, dict) or tables.keys() != allowed.keys():
            raise ValueError("Mapping profile table roles do not match the layout.")
        for name, slot in tables.items():
            if set(slot) != {"columns", "reader", "sheet"}:
                raise ValueError(f"{name}: invalid profile entry.")
            columns, reader, sheet = slot["columns"], slot["reader"], slot["sheet"]
            if (not isinstance(columns, dict)
                    or any(not key.strip() or target not in allowed[name]["fields"]
                           for key, target in columns.items())
                    or len(set(columns.values())) != len(columns)):
                raise ValueError(f"{name}: invalid or overlapping column mappings.")
            if not isinstance(reader, dict) or reader.keys() != {
                "encoding", "delimiter", "header_row", "decimal_separator", "thousands_separator"
            }:
                raise ValueError(f"{name}: invalid reader options.")
            if (reader["encoding"] not in (*ENCODINGS, "auto")
                    or reader["delimiter"] not in (*DELIMITERS, "auto")
                    or type(reader["header_row"]) is not int or not 1 <= reader["header_row"] <= 100000
                    or sheet is not None and (not isinstance(sheet, str) or not sheet.strip())):
                raise ValueError(f"{name}: unsupported reader options or worksheet.")
            Source(name, Path("profile.csv"), "mapping profile", **reader).validate_reader()
        return profile
    except (TypeError, KeyError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Invalid UTF-8 mapping profile or unsupported fields.") from exc


def encode_mapping_profile(uploads: dict[str, Upload], mappings: dict[str, dict[str, str]],
                           mode: str, currency: str) -> bytes:
    """Export setup choices only, with neither input rows nor local paths."""
    content = json.dumps({
        "version": 1, "mode": mode, "currency": currency.strip().upper(),
        "tables": {name: {"columns": mappings[name], "reader": upload.reader_options(), "sheet": upload.sheet}
                   for name, upload in uploads.items()},
    }, indent=2, ensure_ascii=False).encode("utf-8")
    decode_mapping_profile(content, mode)
    return content


def process_retail_upload(uploads: dict[str, Upload], mappings: dict[str, dict[str, str]],
                          *, mode: str, currency: str) -> Dataset:
    """Return a usable result or reject activation if no transaction passed validation."""
    result = run_dataset(uploads, mappings, mode=mode, currency=currency)
    if result.fact.empty:
        raise ValueError("No transaction rows passed validation. Check required values, formats "
                         "and table relationships, then try again.")
    return result
