"""Build an analytical fact with explicit joins and financial measures."""
from decimal import Decimal

import pandas as pd


def join_dimensions(frame: pd.DataFrame, tables: dict[str, pd.DataFrame],
                    joins: list[dict]) -> pd.DataFrame:
    """Enrich a fact while preserving its source ordinal and row count."""
    fact = frame.copy()
    for rule in joins:
        keys = rule["keys"]
        fields = rule["fields"]
        if set(fields) & set(fact):
            raise ValueError("Dimension fields collide with fact fields")
        parent = tables[rule["table"]][keys + fields]
        indicator = "__join_status"
        # Preserve source ordinal independently of merge's generated index.
        joined = fact.reset_index().merge(parent, on=keys, how="left",
                                          validate="many_to_one", indicator=indicator, sort=False)
        if len(joined) != len(fact) or not joined[indicator].eq("both").all():
            raise ValueError(f"Unmatched reference to {rule['table']}")
        fact = joined.drop(columns=indicator).set_index(fact.index.name or "index")
    return fact


def financial_value(row: pd.Series, field: str, mapping: dict) -> Decimal | None:
    """Compute a line value when its inputs are finite and interpretable."""
    fields = ("quantity", "unit_price", "discount") if field == "revenue" else ("quantity", "unit_cost")
    try:
        values = [Decimal(str(row[mapping[key]])) for key in fields]
    except (KeyError, ArithmeticError, ValueError):
        return None
    if not all(value.is_finite() for value in values):
        return None
    if field == "revenue" and not 0 <= values[2] <= 1:
        return None
    if values[0] != values[0].to_integral_value():
        return None
    return values[0] * values[1] * (1 - values[2] if field == "revenue" else 1)


def transform_fact(tables: dict[str, pd.DataFrame], config: dict) -> pd.DataFrame:
    """Map accepted fields into a canonical analytic fact and derive line values."""
    frame = join_dimensions(tables[config["fact"]], tables, config.get("joins", []))
    mapping = config["fields"]
    for canonical, original in mapping.items():
        if canonical in frame and canonical != original:
            raise ValueError(f"Canonical field collision: {canonical}")
        if original in frame and canonical != original:
            frame[canonical] = frame[original]
    if "currency" in config:
        if "currency" in frame:
            raise ValueError("Choose either a currency column or a declared constant")
        frame["currency"] = config["currency"]
    for measure in ("revenue", "cost"):
        if measure in frame:
            raise ValueError(f"Reserved derived column: {measure}")
        frame[measure] = [financial_value(row, measure, mapping) for _, row in frame.iterrows()]
    if "gross_profit" in frame:
        raise ValueError("Reserved derived column: gross_profit")
    frame["gross_profit"] = [
        revenue - cost if revenue is not None and cost is not None else None
        for revenue, cost in zip(frame["revenue"], frame["cost"])
    ]
    if "order_date" in frame:
        if {"year", "month"} & set(frame):
            raise ValueError("Reserved date attributes already present")
        dates = pd.to_datetime(frame["order_date"], errors="coerce")
        frame["year"] = dates.dt.year.astype("Int64")
        frame["month"] = dates.dt.to_period("M").astype("string")
    return frame
