"""Presentation helpers for the dashboard."""
import pandas as pd
import plotly.express as px
import streamlit as st

from components.release_style import BLUE, INK, MUTED
from services.dashboard_data import available_dimensions, filter_fact, metrics

LABELS = {"reporting_period": "Period", "item_type": "Product or service", "item_id": "Item", "store_id": "Store",
          "gross_margin": "Gross margin", "average_order_value": "Average order value",
          "order_count": "Orders", "gross_profit": "Gross profit"}


def label(name):
    return LABELS.get(name, name.replace("_", " ").title())


def reset_filters():
    for key in list(st.session_state):
        if key.startswith("filter:"):
            del st.session_state[key]


def render_filters(dataset):
    with st.sidebar:
        st.subheader("Analysis filters")
        st.caption(dataset.name)
        st.button("Reset filters", on_click=reset_filters)
        selections = {name: st.multiselect(label(name), choices, key=f"filter:{name}")
                      for name, choices in available_dimensions(dataset.fact).items() if choices}
        dates = None
        if "order_date" in dataset.fact and dataset.fact.order_date.notna().any():
            start, end = dataset.fact.order_date.min().date(), dataset.fact.order_date.max().date()
            value = st.date_input("Date range", (start, end), min_value=start, max_value=end, key="filter:date")
            if len(value) == 2:
                dates = value if tuple(value) != (start, end) else None
            else:
                st.caption("Select both dates to apply the range.")
    st.session_state["filter_scope"] = {key: value for key, value in selections.items() if value}
    if dates:
        st.session_state["filter_scope"]["date_range"] = [date.isoformat() for date in dates]
    return filter_fact(dataset.fact, selections, dates), not any(
        selections.get(key) for key in ("item_type", "item_id", "category"))


def kpi_cards(frame, basket_scope, *, results=None):
    if results is None:
        results = metrics(frame, basket_scope=basket_scope)
    for currency, group in results.groupby("currency", dropna=False, sort=False):
        st.subheader(str(currency) if pd.notna(currency) else "Currency unavailable")
        columns = st.columns(3)
        for position, row in enumerate(group.itertuples(index=False)):
            value = row.value
            if row.status != "available":
                display = "Unavailable"
            elif row.unit == "ratio":
                display = f"{value:.1%}"
            elif row.unit == "orders":
                display = f"{value:,}"
            else:
                display = f"{value:,.2f} {row.currency}"
            columns[position % 3].metric(label(row.metric_id), display, help=row.reason or row.method)


def chart_data(frame, dimension, metric):
    if dimension not in frame:
        return pd.DataFrame()
    values = metrics(frame, (dimension,))
    values = values.loc[(values.metric_id == metric) & (values.status == "available")].copy()
    if values.empty:
        return values
    import json
    values["segment"] = values.grouping.map(lambda value: json.loads(value).get(dimension) or "Unknown")
    values["plot_value"] = values.value.map(float)
    if dimension in {"month", "year", "reporting_period"}:
        return values.sort_values("segment")
    return values.sort_values("plot_value", ascending=False)


def render_chart(frame, dimension, metric, *, trend=False, limit=None):
    values = chart_data(frame, dimension, metric)
    if values.empty:
        st.caption(f"{label(metric)} by {label(dimension).lower()} is unavailable.")
        return
    for currency, group in values.groupby("currency", dropna=False, sort=False):
        if limit:
            group = group.head(limit)
        method = px.line if trend else px.bar
        chart = method(group, x="segment", y="plot_value",
                       labels={"segment": label(dimension), "plot_value": label(metric)},
                       title=f"{label(metric)} by {label(dimension).lower()} · {currency}",
                       color_discrete_sequence=[BLUE])
        chart.update_layout(height=315, margin=dict(l=12, r=12, t=52, b=24),
                            font_color=INK, paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
                            xaxis_tickfont_color=MUTED, yaxis_tickfont_color=MUTED)
        chart.update_yaxes(gridcolor="#E2E8F0")
        if metric == "gross_margin":
            chart.update_yaxes(tickformat=".0%")
        st.plotly_chart(chart, width="stretch")
