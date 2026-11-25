"""Streamlit page renderers."""
import hashlib
from dataclasses import replace
import json
from io import BytesIO
from zipfile import BadZipFile

import pandas as pd
import plotly.express as px
import streamlit as st
from openpyxl.utils.exceptions import InvalidFileException

from components.reader_controls import reader_controls
from components.dashboard_ui import kpi_cards, label, render_chart, reset_filters
from services.dashboard_data import Upload, metrics, preview, run_dataset, schema, worksheet_names

INPUT_ERRORS = (ValueError, OSError, KeyError, ArithmeticError, BadZipFile, InvalidFileException)


def _activate(uploads=None, mappings=None, *, mode="related", currency=""):
    try:
        with st.spinner("Validating and processing data…"):
            dataset = run_dataset(uploads, mappings, mode=mode, currency=currency)
    except INPUT_ERRORS as exc:
        st.error(f"Dataset could not be processed. {exc}")
        return
    reset_filters()
    st.session_state["dataset"] = dataset
    st.rerun()


def home():
    st.title("Retail & Services Analytics")
    st.write("Validate business data, reconcile records and explore sales and profitability.")
    st.caption("The sample is synthetic. This project is independent of and unaffiliated with IKEA.")
    st.markdown("**1. Choose a dataset**  ·  **2. Review data quality**  ·  **3. Explore performance**")
    st.write("Start with the sample or upload CSV and XLSX files. Related tables support the full sample schema. Single-table data supports metrics available from its mapped fields.")
    active = st.session_state.get("dataset")
    if active:
        st.info(f"Active dataset: {active.name}")
    confirmed = not active or st.checkbox("Replace the active dataset with the sample")
    if st.button("Use sample data", type="primary", disabled=not confirmed):
        _activate()
    st.page_link(st.session_state["navigation"]["upload"], label="Upload your data")
    st.page_link(st.session_state["navigation"]["quality"], label="Review data quality")
    st.page_link(st.session_state["navigation"]["executive"], label="Explore performance")


def upload_page():
    st.title("Data Upload")
    st.caption("CSV reader settings support multiple encodings and delimiters. XLSX requires a worksheet. Maximum 20 MiB per file and 40 MiB per run.")
    layout = st.radio("Dataset layout", ("Single transaction table", "Four related tables"), horizontal=True)
    mode = "single" if layout.startswith("Single") else "related"
    uploads, mappings = {}, {}
    ready = True
    previews = st.session_state.setdefault("upload_previews", {})
    current_slots = set()
    for name, fields in schema(mode).items():
        with st.expander(label(name), expanded=True):
            file = st.file_uploader(f"Upload {label(name)}", type=["csv", "xlsx"], key=f"file:{mode}:{name}")
            if file is None:
                ready = False
                continue
            draft = Upload(file.name, file.getvalue())
            identity = hashlib.sha256(draft.content).hexdigest()[:16]
            try:
                sheets = worksheet_names(draft)
                sheet = st.selectbox("Worksheet", sheets, key=f"sheet:{name}:{identity}") if sheets else None
                draft = reader_controls(replace(draft, sheet=sheet), f"retail:{name}:{identity}:{sheet}")
                slot = (mode, name)
                current_slots.add(slot)
                key = (identity, sheet, tuple(draft.reader_options().items()))
                entry = previews.get(slot)
                if entry is None or entry[0] != key:
                    entry = (key, *preview(draft))
                    previews[slot] = entry
                _, table, profile = entry
            except INPUT_ERRORS as exc:
                st.error(f"Cannot preview {label(name)}. {exc}")
                ready = False
                continue
            uploads[name] = draft
            st.caption(f"{profile['rows']:,} rows · {profile['columns']} columns · {profile['parser']}")
            for warning in profile["ingestion_warnings"]:
                st.warning(warning)
            st.dataframe(table, hide_index=True, width="stretch")
            st.dataframe([{"Column": column, "Detected type": evidence["candidate_type"] or "Unknown",
                           "Missing": evidence["missing_count"]}
                          for column, evidence in profile["column_profiles"].items()], hide_index=True)
            aliases = {}
            for target in fields["fields"]:
                options = [None, *table.columns]
                selected = st.selectbox(
                    label(target) + (" *" if target in fields["required"] else ""),
                    options, index=options.index(target) if target in options else 0,
                    format_func=lambda value: "Unmapped" if value is None else value,
                    key=f"map:{mode}:{name}:{identity}:{sheet}:{target}")
                if selected is not None:
                    if selected in aliases:
                        ready = False
                        st.warning(f"{selected} maps to multiple fields.")
                    aliases[selected] = target
            effective = [aliases.get(column, column) for column in table.columns]
            missing = set(fields["required"]) - set(effective)
            if missing:
                st.warning("Required fields: " + ", ".join(sorted(missing)))
                ready = False
            mappings[name] = aliases
    for slot in set(previews) - current_slots:
        del previews[slot]
    currency = st.text_input("Transaction currency", placeholder="EUR",
                             help="Required for related tables. Leave blank in single-table mode when a currency column is mapped.")
    if currency and (len(currency.strip()) != 3 or not currency.strip().isascii()
                     or not currency.strip().isalpha()):
        st.warning("Enter a three-letter transaction currency.")
        ready = False
    if mode == "related" and not currency.strip():
        ready = False
    active = st.session_state.get("dataset")
    confirmed = not active or st.checkbox("Replace the active dataset after this run succeeds")
    if st.button("Validate and run", type="primary", disabled=not ready or not confirmed):
        _activate(uploads, mappings, mode=mode, currency=currency)
    if st.button("Use sample data", disabled=not confirmed):
        _activate()


def _dataset():
    dataset = st.session_state.get("dataset")
    if dataset is None:
        st.info("Choose sample data or upload your own dataset to continue.")
        st.page_link(st.session_state["navigation"]["home"], label="Go to Home")
    return dataset


def quality_page():
    st.title("Data Quality")
    dataset = _dataset()
    if dataset is None:
        return
    st.caption(f"{dataset.name} · Whole-dataset quality before analytical filters")
    counts = pd.DataFrame.from_dict(dataset.reconciliation["record_counts"], orient="index").rename_axis("Table")
    columns = st.columns(4)
    for card, name in zip(columns, ("input", "accepted", "duplicates", "quarantine")):
        card.metric(label(name), f"{counts[name].sum():,}")
    score = dataset.quality.get("score")
    st.metric("Quality score", f"{score:.2f}%" if score is not None else "Unavailable",
              help="Passed eligible row-by-rule evaluations divided by all eligible scored evaluations.")
    st.dataframe(counts, width="stretch")
    chart = px.bar(counts.reset_index(), x="Table", y=["input", "accepted"], barmode="group",
                   title="Original versus accepted records")
    st.plotly_chart(chart, width="stretch")
    issues = pd.read_csv(BytesIO(dataset.reports["quality-issues.csv"]),
                         dtype=str, keep_default_na=False)
    missing = [{"Column": f"{table['name']}.{name}", "Missing": evidence["missing_count"]}
               for table in dataset.profile["tables"] for name, evidence in table["column_profiles"].items()
               if evidence["missing_count"]]
    if missing:
        st.plotly_chart(px.bar(pd.DataFrame(missing), x="Column", y="Missing", title="Missing values"), width="stretch")
    if not issues.empty:
        severities = issues.groupby("severity").size().rename("Incidents").reset_index()
        st.plotly_chart(px.bar(severities, x="severity", y="Incidents", title="Incidents by severity"), width="stretch")
        errors = issues.loc[issues.severity.eq("ERROR")].groupby("rule_id").size().rename("Errors").reset_index()
        if not errors.empty:
            st.plotly_chart(px.bar(errors, x="rule_id", y="Errors", title="Errors by rule"), width="stretch")
        choices = st.multiselect("Incident severity", sorted(issues.severity.unique()))
        st.dataframe(issues.loc[issues.severity.isin(choices)] if choices else issues, width="stretch")
    else:
        st.success("No validation incidents recorded.")
    with st.expander("Financial reconciliation"):
        st.json(dataset.reconciliation["financial_by_currency"])
    choices = sorted(dataset.reports)
    artifact = st.selectbox("Report or quarantine export", choices)
    st.download_button("Download selected export", dataset.reports[artifact], file_name=artifact.split("/")[-1])


def analysis_page(title, frame, basket_scope):
    st.title(title)
    dataset = _dataset()
    if dataset is None:
        return
    st.caption(f"{dataset.name} · {len(frame):,} matching lines · Financial charts are separated by currency")
    quarantine = sum(row["quarantine"] for row in dataset.reconciliation["record_counts"].values())
    if quarantine:
        st.warning(f"{quarantine:,} input records were quarantined. Review Data Quality for coverage.")
    if frame.empty:
        st.info("No rows match the active filters.")
        return
    if title == "Executive Overview":
        kpi_cards(frame, basket_scope)
        left, right = st.columns(2)
        with left:
            render_chart(frame, "month", "revenue", trend=True)
            render_chart(frame, "country", "revenue", limit=10)
        with right:
            render_chart(frame, "item_type", "revenue")
            render_chart(frame, "category", "gross_profit", limit=10)
        render_chart(frame, "store_id", "revenue", limit=10)
        render_chart(frame, "item_id", "revenue", limit=10)
        return
    options = [dimension for dimension in ("country", "store_id", "item_id", "category", "item_type", "month")
               if dimension in frame]
    if not options:
        st.info("Map a business dimension to compare segments.")
        return
    dimension = st.selectbox("Drill down by", options, format_func=label)
    if title == "Sales Performance":
        render_chart(frame, "month", "revenue", trend=True)
        render_chart(frame, dimension, "revenue", limit=15)
        contribution = metrics(frame, (dimension,))
        contribution = contribution.loc[contribution.metric_id.eq("revenue")
                                        & contribution.status.eq("available")].copy()
        for currency, segment in contribution.groupby("currency"):
            total = metrics(frame.loc[frame.currency.eq(currency)])
            value = total.loc[total.metric_id.eq("revenue") & total.status.eq("available"), "value"]
            if len(value) and value.iloc[0] > 0:
                segment = segment.copy()
                segment["Segment"] = segment.grouping.map(lambda item: json.loads(item).get(dimension) or "Unknown")
                segment["Revenue share"] = segment.value.map(lambda amount: float(amount / value.iloc[0]))
                st.dataframe(segment[["Segment", "Revenue share"]].sort_values("Revenue share", ascending=False),
                             hide_index=True, column_config={
                                 "Revenue share": st.column_config.NumberColumn(format="percent")})
        st.caption("Period-over-period growth requires an approved comparable-period policy.")
    else:
        render_chart(frame, dimension, "gross_profit", limit=15)
        render_chart(frame, dimension, "gross_margin")
        margin = metrics(frame, (dimension,))
        margin = margin.loc[margin.metric_id.eq("gross_margin") & margin.status.eq("available")]
        if not margin.empty:
            st.subheader("Lowest margins")
            st.dataframe(margin.sort_values("value").head(10)[["currency", "grouping", "value"]],
                         hide_index=True, column_config={"value": st.column_config.NumberColumn(format="percent")})
        comparison = metrics(frame, (dimension,))
        comparison = comparison.loc[comparison.metric_id.isin(["revenue", "cost"])
                                    & comparison.status.eq("available")].copy()
        for currency, group in comparison.groupby("currency"):
            group = group.copy()
            group["Segment"] = group.grouping.map(lambda value: json.loads(value).get(dimension) or "Unknown")
            group["Amount"] = group.value.map(float)
            st.plotly_chart(px.bar(group, x="Segment", y="Amount", color="metric_id", barmode="group",
                                   title=f"Revenue versus cost · {currency}"), width="stretch")
    st.dataframe(metrics(frame, (dimension,), basket_scope=basket_scope), hide_index=True, width="stretch")


def explorer(frame):
    st.title("Data Explorer")
    dataset = _dataset()
    if dataset is None:
        return
    names = ["Analytical fact", *dataset.tables]
    target = st.selectbox("Dataset", names)
    records = frame if target == names[0] else dataset.tables[target]
    if target != names[0]:
        st.caption("Accepted source table · Global analytical filters apply to the analytical fact.")
    columns = st.multiselect("Columns", list(records), default=list(records), key=f"explore:{target}")
    query = st.text_input("Search selected columns")
    if not columns:
        st.info("Select at least one column.")
        return
    records = records[columns]
    if query:
        records = records.loc[records.astype("string").apply(
            lambda column: column.str.contains(query, case=False, regex=False, na=False)).any(axis=1)]
    st.caption(f"{len(records):,} matching rows")
    if records.empty:
        st.info("No matching records.")
        return
    st.dataframe(records, hide_index=True, width="stretch")
    st.download_button("Download filtered CSV", records.to_csv(index=False), "filtered.csv", "text/csv")
    if target == names[0]:
        _, basket_scope = st.session_state["analysis_scope"]
        results = metrics(frame, basket_scope=basket_scope)
        results["filter_scope"] = json.dumps(st.session_state.get("filter_scope", {}), sort_keys=True)
        st.download_button("Download dashboard KPIs", results.to_csv(index=False),
                           "dashboard-kpis.csv", "text/csv", help="Uses global filters before table search.")
