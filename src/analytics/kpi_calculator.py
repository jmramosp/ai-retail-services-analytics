"""Calculate reproducible retail KPIs from an accepted analytical fact."""
import json
from decimal import Decimal

import pandas as pd


METHODS = {
    "revenue": "sum(line revenue)", "cost": "sum(line cost)",
    "gross_profit": "revenue minus cost", "gross_margin": "gross profit divided by revenue",
    "order_count": "distinct order keys", "average_order_value": "revenue divided by distinct orders",
    "service_attachment_rate": "orders with product and service divided by orders with product",
}


def calculate_kpis(frame: pd.DataFrame, *, group_by: tuple[str, ...] = (),
                   filters: dict | None = None, source: str = "accepted fact",
                   order_keys: tuple[str, ...] = ("order_id",)) -> list[dict]:
    """Return structured metrics per currency and requested grouping."""
    filters = filters or {}
    if len(set(group_by)) != len(group_by) or "currency" in group_by:
        raise ValueError("Grouping columns must be unique; currency is grouped automatically")
    for field, value in filters.items():
        if field not in frame:
            raise ValueError(f"Unknown filter field: {field}")
        frame = frame.loc[frame[field].isin(value) if isinstance(value, list) else frame[field].eq(value)]
    dims = list(group_by)
    absent = set(dims) - set(frame)
    if absent:
        raise ValueError(f"Unknown grouping: {sorted(absent)}")
    rows = []
    groups = ["currency", *dims] if "currency" in frame else dims
    partitions = frame.groupby(groups, dropna=False, sort=True) if groups and len(frame) else [((), frame)]
    for key, bucket in partitions:
        key = key if isinstance(key, tuple) else (key,)
        group = {name: None if pd.isna(value) else str(value) for name, value in zip(groups, key)}
        currency = group.pop("currency", None)
        currency_ok = currency is not None and bool(currency.strip())
        count = (len(bucket[list(order_keys)].drop_duplicates()) if order_keys
                 and set(order_keys) <= set(bucket) and not bucket[list(order_keys)].isna().any(axis=None)
                 else None)
        values = {measure: sum(bucket[measure], Decimal(0)) if currency_ok and measure in bucket
                  and not bucket[measure].isna().any() else None for measure in ("revenue", "cost")}
        revenue, cost = values["revenue"], values["cost"]
        profit = revenue - cost if revenue is not None and cost is not None else None
        attachment = None
        attached = product_orders = None
        type_filter = "item_type" in filters or "item_type" in dims or any(
            field not in {"currency", "order_id", "order_date", "month", "year", "country",
                          "store_id", "channel", "customer_segment"} for field in [*dims, *filters])
        if count is not None and "item_type" in bucket and not type_filter and bucket["item_type"].isin(
                ["Product", "Service"]).all():
            products = set(bucket.loc[bucket.item_type.eq("Product"), list(order_keys)].itertuples(index=False, name=None))
            services = set(bucket.loc[bucket.item_type.eq("Service"), list(order_keys)].itertuples(index=False, name=None))
            attached, product_orders = len(products & services), len(products)
            attachment = Decimal(attached) / product_orders if product_orders else None
        metrics = {
            "revenue": (revenue, revenue, None, "Missing currency or revenue inputs"),
            "cost": (cost, cost, None, "Missing currency or cost inputs"),
            "gross_profit": (profit, profit, None, "Revenue and cost must share complete coverage"),
            "gross_margin": (profit / revenue if profit is not None and revenue else None,
                             profit, revenue, "Missing profit or zero revenue"),
            "order_count": (count, count, None, "Missing valid order keys"),
            "average_order_value": (revenue / count if revenue is not None and count else None,
                                    revenue, count, "Missing revenue or no eligible orders"),
            "service_attachment_rate": (attachment, attached, product_orders,
                                        "Incomplete basket classification, line-level scope or no product orders"),
        }
        for metric, (value, numerator, denominator, reason) in metrics.items():
            unit = "ratio" if metric in {"gross_margin", "service_attachment_rate"} else (
                "orders" if metric == "order_count" else "currency")
            rows.append(dict(metric_id=metric, value=value, unit=unit, currency=currency,
                             period=group.get("month"), grouping=json.dumps(group, sort_keys=True),
                             filter_scope=json.dumps(filters, sort_keys=True), record_count=len(bucket),
                             data_source=source, method=METHODS[metric], numerator=numerator, denominator=denominator,
                             status="available" if value is not None else "unavailable",
                             reason="" if value is not None else reason))
    return rows
