"""Domain-neutral typed views and structured, bounded aggregations."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.ingestion.data_loader import LoadedTable, numeric_token


AGGREGATIONS = ("SUM", "COUNT", "DISTINCT COUNT", "AVERAGE", "MIN", "MAX", "MEDIAN")
DATE_GRAINS = {"Day": "D", "Month": "M", "Quarter": "Q", "Year": "Y"}


@dataclass
class GenericResult:
    frame: pd.DataFrame
    lineage: dict


def typed_view(table: LoadedTable, types: dict[str, str]) -> pd.DataFrame:
    """Convert columns on demand, retaining missing and invalid values as nulls."""
    frame = table.frame.copy()
    for column in frame:
        kind = types.get(column)
        raw = frame[column]
        if kind in {"integer", "number"}:
            numeric = pd.to_numeric(raw.map(lambda value: numeric_token(value, table.source)), errors="coerce")
            valid = np.isfinite(numeric)
            if kind == "integer":
                valid &= numeric.mod(1).eq(0)
            frame[column] = numeric.where(valid)
        elif kind == "date":
            frame[column] = pd.to_datetime(raw, format="ISO8601", errors="coerce")
        elif kind == "boolean":
            frame[column] = raw.astype("string").str.strip().str.lower().map({"true": True, "false": False}).astype("boolean")
        else:
            text = raw.astype("string")
            frame[column] = text.mask(text.str.strip().eq(""))
    return frame


def aggregate_metric(frame: pd.DataFrame, operation: str, *, dataset: str, measure: str | None = None,
                     dimensions: tuple[str, ...] = (), date_grains: dict[str, str] | None = None,
                     compatible_units: bool = False, unit_column: str | None = None,
                     descending: bool = True) -> GenericResult:
    """Aggregate explicit columns and preserve the calculation's provenance."""
    if operation not in AGGREGATIONS or len(set(dimensions)) != len(dimensions) or "value" in dimensions:
        raise ValueError("Choose a supported aggregation and distinct dimensions.")
    required = set(dimensions)
    if measure is not None:
        required.add(measure)
    if unit_column:
        required.add(unit_column)
    if required - set(frame):
        raise ValueError("A selected column is unavailable.")
    numerical = operation not in {"COUNT", "DISTINCT COUNT"}
    if operation != "COUNT" and measure is None:
        raise ValueError("Choose a measure.")
    if numerical and (not pd.api.types.is_numeric_dtype(frame[measure])
                      or pd.api.types.is_bool_dtype(frame[measure])):
        raise ValueError("This aggregation requires a numeric measure.")
    if numerical and not compatible_units:
        raise ValueError("Confirm compatible units or currency before aggregating amounts.")
    if numerical and unit_column:
        values = frame.loc[frame[measure].notna(), unit_column]
        if values.isna().any() or values.eq("").any():
            raise ValueError("Measure values have missing units or currency.")
        if values.nunique() > 1 and unit_column not in dimensions:
            raise ValueError("Group by the unit or currency column to keep amounts separate.")
    data = frame.copy()
    for column, grain in (date_grains or {}).items():
        if column not in dimensions or grain not in DATE_GRAINS or not pd.api.types.is_datetime64_any_dtype(data[column]):
            raise ValueError("Date granularity requires a date dimension.")
        data[column] = data[column].dt.to_period(DATE_GRAINS[grain]).astype("string")
    method = {"COUNT": "count", "DISTINCT COUNT": "nunique", "AVERAGE": "mean",
              "MIN": "min", "MAX": "max", "MEDIAN": "median"}.get(operation)
    if dimensions:
        group = data.groupby(list(dimensions), dropna=False, sort=False)
        if measure is None:
            result = group.size()
        elif operation == "SUM":
            result = group[measure].sum(min_count=1)
        else:
            result = group[measure].agg(method)
        output = result.rename("value").reset_index()
    else:
        value = len(data) if measure is None else (data[measure].sum(min_count=1) if operation == "SUM"
                                                 else data[measure].agg(method))
        output = pd.DataFrame({"value": [value]})
    output = output.sort_values("value", ascending=not descending, kind="stable", ignore_index=True)
    fields = tuple(dict.fromkeys((*dimensions, *(c for c in (measure, unit_column) if c))))
    return GenericResult(output, {"operation": "aggregate_metric", "aggregation": operation,
                                  "inputs": [f"{dataset}.{name}" for name in fields] or [f"{dataset}.*"],
                                  "date_grains": date_grains or {}, "output_type": str(output.value.dtype)})
