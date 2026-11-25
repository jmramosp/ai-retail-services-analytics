"""Describe raw tables before validation or cleaning."""
import argparse
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import Source, load_sources
from src.ingestion.data_loader import LoadedTable, load_table, numeric_token

LOGGER = logging.getLogger(__name__)


def _missing(raw: pd.Series) -> pd.Series:
    return raw.isna() | raw.map(lambda value: isinstance(value, str) and not value.strip())


def _column_profile(raw: pd.Series, declared: str | None, source: Source) -> dict:
    values = raw.loc[~_missing(raw)]
    candidate = None
    distribution = None
    numeric = pd.Series(dtype=float)
    if not values.empty:
        text = values.astype(str)
        normalized = values.map(lambda value: numeric_token(value, source))
        numeric = pd.to_numeric(normalized, errors="coerce")
        numeric = numeric[np.isfinite(numeric)]
        if len(numeric) == len(values) and not text.str.fullmatch(r"[+-]?0[0-9]+").any():
            candidate = "integer" if normalized.astype(str).str.fullmatch(r"[+-]?\d+").all() else "number"
        elif text.str.fullmatch(r"\d{4}-\d{2}-\d{2}(?:[ T]00:00:00)?").all():
            if pd.to_datetime(text, format="ISO8601", errors="coerce").notna().all():
                candidate = "date"
        if candidate is None:
            candidate = "text"
        if not numeric.empty:
            summary = numeric.astype(float).describe()
            distribution = {
                str(key): float(value) if np.isfinite(value) else None
                for key, value in summary.items()
            }
    return {
        "declared_type": declared,
        "loaded_dtype": str(raw.dtype),
        "candidate_type": candidate,
        "missing_count": int(len(raw) - len(values)),
        "distinct_count": int(values.nunique()),
        "representative_values": [str(value) for value in values.drop_duplicates().head(5)],
        "finite_numeric_count": len(numeric),
        "mixed_numeric_values": 0 < len(numeric) < len(values),
        "numeric_distribution": distribution,
    }


def profile_table(table: LoadedTable) -> dict:
    """Return descriptive evidence without mutating the loaded frame."""
    source, frame = table.source, table.frame
    fields = source.primary_key
    key_profile = None
    if fields and set(fields).issubset(frame.columns):
        key = frame.loc[:, list(fields)]
        missing = key.apply(_missing).any(axis=1)
        comparable = key.loc[~missing]
        key_profile = {
            "missing_rows": int(missing.sum()),
            "duplicate_rows": int(comparable.duplicated(keep=False).sum()),
        }
    return {
        "name": source.name,
        "source": source.path.name,
        "sha256": table.sha256,
        "sheet": source.sheet,
        "parser": {"encoding": source.encoding, "delimiter": source.delimiter}
        if source.path.suffix.lower() == ".csv" else {"engine": "openpyxl", "data_only": True},
        "header_row": source.header_row,
        "decimal_separator": source.decimal_separator,
        "thousands_separator": source.thousands_separator,
        "ingestion_warnings": list(table.ingestion_warnings),
        "grain": source.grain,
        "rows": len(frame),
        "columns": len(frame.columns),
        "headers": list(table.source_headers),
        "exact_repeats": int(frame.duplicated().sum()),
        "declared_primary_key": list(fields),
        "key_profile": key_profile,
        "column_profiles": {
            name: _column_profile(frame[name], source.types.get(name), source) for name in frame.columns
        },
    }


def main() -> int:
    """Run the checkpoint profiling entry point and publish a new report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        sources = load_sources(args.config)
        output = args.output_dir.resolve()
        if any(output == s.path.parent or s.path.parent in output.parents for s in sources):
            raise ValueError("The output directory must be outside all source directories")
        reports = []
        for source in sources:
            LOGGER.info("Profiling %s", source.name)
            reports.append(profile_table(load_table(source)))
        payload = json.dumps({"tables": reports}, indent=2, ensure_ascii=False, allow_nan=False)
        output.mkdir(parents=True, exist_ok=False)
        (output / "profiling-report.json").write_text(payload + "\n", encoding="utf-8")
    except (ValueError, OSError) as exc:
        LOGGER.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
