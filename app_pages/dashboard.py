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
from services.safe_exports import spreadsheet_safe_csv
from components.release_style import BLUE, NEGATIVE, POSITIVE, YELLOW, demo_notice, release_header
from components.dashboard_ui import chart_data, kpi_cards, label, render_chart, reset_filters
from services.dashboard_data import (
    Upload, decode_mapping_profile, encode_mapping_profile, metrics, missing_retail_kpi_inputs,
    preview, process_retail_upload, run_dataset, schema,
    suggest_retail_mapping, worksheet_names,
)

INPUT_ERRORS = (ValueError, OSError, KeyError, ArithmeticError, BadZipFile, InvalidFileException)


def _activate(uploads=None, mappings=None, *, mode="related", currency=""):
    try:
        with st.spinner("Validating and processing data…"):
            dataset = (run_dataset() if uploads is None else
                       process_retail_upload(uploads, mappings, mode=mode, currency=currency))
    except INPUT_ERRORS as exc:
        st.error(f"Dataset could not be processed. {exc}")
        return
    reset_filters()
    st.session_state["dataset"] = dataset
    if uploads is not None:
        st.switch_page(st.session_state["navigation"]["executive"])
    st.rerun()


def home():
    release_header("Retail & Services Analytics", "From source files to a validated executive dashboard.")
    st.write("Validate business data, reconcile records and explore sales and profitability.")
    st.caption("This is an independent portfolio project. All datasets are synthetic and do not represent actual IKEA business data. This project is not affiliated with, endorsed by, or sponsored by IKEA.")
    st.markdown("**1. Choose a dataset**  ·  **2. Process your data**  ·  **3. Explore the dashboard**")
    st.write("Start with the sample or upload CSV and XLSX files. Related tables support the full sample schema. Single-table data supports metrics available from its mapped fields.")
    active = st.session_state.get("dataset")
    if active:
        st.info(f"Active dataset: {active.name}")
    confirmed = not active or st.checkbox("Replace the active dataset with the sample")
    if st.button("Use sample data", type="primary", disabled=not confirmed):
        _activate()
    st.page_link(st.session_state["navigation"]["upload"], label="Upload your data")
    st.page_link(st.session_state["navigation"]["quality"], label="Review data quality")
    st.page_link(st.session_state["navigation"]["executive"], label="Open Executive Dashboard")
    st.page_link(st.session_state["navigation"]["advanced"], label="Open Advanced Settings")


def upload_page():
    release_header("Data Upload", "Map source columns and process your Retail data.")
    demo_notice()
    st.caption("CSV reader settings support multiple encodings and delimiters. XLSX requires a worksheet. Maximum 20 MiB per file and 40 MiB per run.")
    layout = st.radio("Dataset layout", ("Single transaction table", "Four related tables"), horizontal=True)
    mode = "single" if layout.startswith("Single") else "related"
    with st.expander("Reuse a mapping profile"):
        profile_file = st.file_uploader("Mapping profile (JSON)", type=["json"], key=f"profile:{mode}")
        if st.button("Apply mapping profile", disabled=profile_file is None, key=f"apply:{mode}"):
            try:
                profile = decode_mapping_profile(profile_file.getvalue(), mode)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.session_state[f"retail_profile:{mode}"] = profile
                version_key = f"retail_profile_revision:{mode}"
                st.session_state[version_key] = st.session_state.get(version_key, 0) + 1
                st.success("Profile loaded. Review mappings and reader settings before processing.")
    imported = st.session_state.get(f"retail_profile:{mode}", {})
    revision = st.session_state.get(f"retail_profile_revision:{mode}", 0)
    uploads, mappings = {}, {}
    mapped_columns = set()
    ready = True
    previews = st.session_state.setdefault("upload_previews", {})
    current_slots = set()
    for name, fields in schema(mode).items():
        with st.expander(label(name), expanded=True):
            file = st.file_uploader(f"Upload {label(name)}", type=["csv", "xlsx"], key=f"file:{mode}:{name}")
            if file is None:
                ready = False
                continue
            saved = imported.get("tables", {}).get(name, {})
            draft = Upload(file.name, file.getvalue(), **saved.get("reader", {}))
            identity = hashlib.sha256(draft.content).hexdigest()[:16]
            try:
                sheets = worksheet_names(draft)
                preferred = saved.get("sheet")
                if preferred and preferred not in sheets:
                    st.warning("Saved worksheet is unavailable. Review the worksheet selection.")
                sheet = st.selectbox("Worksheet", sheets, index=sheets.index(preferred) if preferred in sheets else 0,
                                     key=f"sheet:{name}:{identity}:{revision}") if sheets else None
                draft = reader_controls(replace(draft, sheet=sheet),
                                        f"retail:{name}:{identity}:{sheet}:{revision}", use_saved=bool(saved))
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
            suggested, ambiguous = suggest_retail_mapping(list(table.columns), mode, name)
            for original, target in saved.get("columns", {}).items():
                if original in table.columns:
                    suggested[target] = original
                    ambiguous.pop(target, None)
                else:
                    st.warning(f"Saved source column is missing: {original}. Review {label(target)}.")
            if suggested:
                st.caption("Review the suggested mappings before processing.")
            for target, candidates in ambiguous.items():
                st.warning(f"Choose the source for {label(target)}: {', '.join(candidates)}.")
            aliases = {}
            for target in fields["fields"]:
                options = [None, *table.columns]
                selected = st.selectbox(
                    label(target) + (" *" if target in fields["required"] else ""),
                    options, index=options.index(suggested.get(target)),
                    format_func=lambda value: "Unmapped" if value is None else value,
                    key=f"map:{mode}:{name}:{key}:{revision}:{target}")
                if selected is not None:
                    if selected in aliases:
                        ready = False
                        st.warning(f"{selected} maps to multiple fields.")
                    aliases[selected] = target
            effective = [aliases.get(column, column) for column in table.columns]
            if len(set(effective)) != len(effective):
                st.warning("Mappings produce duplicate column names. Choose distinct targets.")
                ready = False
            mapped_columns.update(field for field in effective if field in fields["fields"])
            missing = set(fields["required"]) - set(effective)
            if missing:
                st.warning("Required fields: " + ", ".join(sorted(missing)))
                ready = False
            mappings[name] = aliases
    for slot in set(previews) - current_slots:
        del previews[slot]
    currency = st.text_input("Transaction currency", placeholder="EUR", value=imported.get("currency", ""),
                             key=f"retail_currency:{mode}:{revision}",
                             help="Required for related tables. Leave blank in single-table mode when a currency column is mapped.")
    if currency and (len(currency.strip()) != 3 or not currency.strip().isascii()
                     or not currency.strip().isalpha()):
        st.warning("Enter a three-letter transaction currency.")
        ready = False
    if uploads:
        missing_inputs = missing_retail_kpi_inputs(list(mapped_columns), mode, currency)
        if missing_inputs:
            with st.expander("KPI field coverage"):
                st.caption("Field availability only. Values and relationships are validated during processing.")
                for metric, fields in missing_inputs.items():
                    st.write(f"{metric}: missing {', '.join(fields)}")
    if mode == "single" and currency.strip() and "currency" in mapped_columns:
        st.warning("Choose the currency column or a declared currency, not both.")
        ready = False
    if mode == "related" and not currency.strip():
        ready = False
    active = st.session_state.get("dataset")
    confirmed = not active or st.checkbox("Replace the active dataset after this run succeeds")
    if ready and uploads:
        content = encode_mapping_profile(uploads, mappings, mode, currency)
        st.download_button("Download mapping profile", content, "retail-mapping.json", "application/json",
                           help="Includes source headers and reader settings. No source rows.")
    if st.button("Process Data & Generate Dashboard", type="primary", disabled=not ready or not confirmed):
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
    release_header("Data Quality", "Review coverage, exclusions and reconciliation.")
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
                   title="Original versus accepted records", color_discrete_sequence=[BLUE, YELLOW])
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
    st.download_button("Download selected export", (spreadsheet_safe_csv(dataset.reports[artifact]) if artifact.endswith(".csv") else dataset.reports[artifact]), file_name=artifact.split("/")[-1])


def executive_dashboard(frame, basket_scope):
    """Show the business views over one shared Retail scope."""
    active = st.session_state.get("dataset")
    currencies = sorted({str(currency) for currency in frame["currency"].dropna()}) if "currency" in frame else []
    dates = frame["order_date"].dropna() if "order_date" in frame else pd.Series(dtype="datetime64[ns]")
    context = [active.name if active is not None else "No dataset selected"]
    if not dates.empty:
        context.append(f"{dates.min():%d %b %Y} to {dates.max():%d %b %Y}")
    if currencies:
        context.append(", ".join(currencies))
    release_header("Executive Dashboard", " | ".join(context))
    dataset = _dataset()
    if dataset is None or not _analysis_context(dataset, frame):
        return
    section = st.radio("Business view",
                       ("Executive Overview", "Sales Performance", "Profitability",
                        "Products & Stores", "Time Analysis"), horizontal=True)
    if section == "Executive Overview":
        results = metrics(frame, basket_scope=basket_scope)
        _quality_overview(dataset)
        _overview(frame, basket_scope, results)
        with st.expander("Performance highlights"):
            _executive_summary(frame, results)
    elif section in ("Sales Performance", "Profitability"):
        _segment_analysis(section, frame, basket_scope)
    elif section == "Products & Stores":
        for dimension in ("item_id", "store_id"):
            st.subheader("Products" if dimension == "item_id" else "Stores")
            render_chart(frame, dimension, "revenue", limit=10)
            render_chart(frame, dimension, "gross_profit", limit=10)
    else:
        _time_analysis(frame)


def _analysis_context(dataset, frame):
    st.caption(f"{dataset.name} · {len(frame):,} matching lines · Financial charts are separated by currency")
    scope = st.session_state.get("filter_scope", {})
    if scope:
        with st.expander("Active filters"):
            st.json(scope)
    quarantine = sum(row["quarantine"] for row in dataset.reconciliation["record_counts"].values())
    if quarantine:
        st.warning(f"{quarantine:,} input records were quarantined. Review Data Quality for coverage.")
    if frame.empty:
        st.info("No rows match the active filters.")
        return False
    return True


def _executive_summary(frame, results):
    """Summarize supported amounts and leaders, separately for each currency."""
    st.subheader("Performance highlights")
    revenue = results.loc[results.metric_id.eq("revenue") & results.status.eq("available")]
    if revenue.empty:
        st.caption("Revenue highlights are unavailable for the current selection.")
        return
    rankings = [
        ("Highest-revenue country", chart_data(frame, "country", "revenue")),
        ("Highest-revenue category", chart_data(frame, "category", "revenue")),
        ("Highest-gross-profit store", chart_data(frame, "store_id", "gross_profit")),
    ]
    for row in revenue.itertuples(index=False):
        st.write(f"{row.currency} revenue in the current selection: {row.value:,.2f}.")
        for caption, groups in rankings:
            if groups.empty:
                continue
            candidates = groups.loc[groups.currency.eq(row.currency) & groups.segment.ne("Unknown")]
            if candidates.empty:
                continue
            highest = candidates.value.max()
            leaders = sorted(candidates.loc[candidates.value.eq(highest), "segment"].unique())
            shown = ", ".join(leaders[:3])
            extra = f" (+{len(leaders) - 3} tied)" if len(leaders) > 3 else ""
            st.text(f"{row.currency} {caption}: {shown}{extra} ({highest:,.2f}).")


def _quality_overview(dataset):
    counts = dataset.reconciliation["record_counts"]
    accepted = sum(row["accepted"] for row in counts.values())
    quarantine = sum(row["quarantine"] for row in counts.values())
    duplicates = sum(row["duplicates"] for row in counts.values())
    status_color = NEGATIVE if quarantine else POSITIVE
    st.markdown(
        f"**Dataset quality** · {accepted:,} accepted · {duplicates:,} duplicates excluded · "
        f":{('red' if status_color == NEGATIVE else 'green')}[{quarantine:,} quarantined]"
    )
    st.page_link(st.session_state["navigation"]["quality"], label="Review data quality")


def _overview(frame, basket_scope, results):
    with st.container(key="retail_kpis"):
        kpi_cards(frame, basket_scope, results=results)
    left, right = st.columns(2)
    with left:
        render_chart(frame, "month", "revenue", trend=True)
        render_chart(frame, "country", "revenue", limit=10)
        render_chart(frame, "store_id", "revenue", limit=10)
    with right:
        render_chart(frame, "month", "gross_profit", trend=True)
        render_chart(frame, "item_type", "revenue")
        render_chart(frame, "category", "gross_profit", limit=10)
    st.caption("Units sold is unavailable until the treatment of returns and services is defined.")


def _time_analysis(frame):
    if "order_date" not in frame or not frame.order_date.notna().any():
        st.info("Map and validate an order date to see time analysis.")
        return
    grain = st.selectbox("Period", ("Month", "Quarter", "Year"))
    frequency = {"Month": "M", "Quarter": "Q", "Year": "Y"}[grain]
    dated = frame.loc[frame.order_date.notna()].copy()
    dated["reporting_period"] = dated.order_date.dt.to_period(frequency).astype("string")
    if len(dated) != len(frame):
        st.caption(f"{len(frame) - len(dated):,} undated lines are excluded from period charts.")
    render_chart(dated, "reporting_period", "revenue", trend=True)
    render_chart(dated, "reporting_period", "gross_profit", trend=True)
    st.caption("Year-over-year growth is unavailable until comparable-period rules are approved.")


def analysis_page(title, frame, basket_scope):
    """Retain the standalone sales and profitability entry points."""
    st.title(title)
    dataset = _dataset()
    if dataset is not None and _analysis_context(dataset, frame):
        _segment_analysis(title, frame, basket_scope)


def _segment_analysis(title, frame, basket_scope):
    options = [dimension for dimension in ("country", "store_id", "item_id", "category", "item_type", "month")
               if dimension in frame]
    if not options:
        st.info("Map a business dimension to compare segments.")
        return
    dimension = st.selectbox("Drill down by", options, format_func=label, key=f"segment:{title}")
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
    st.download_button("Download filtered CSV", spreadsheet_safe_csv(records.to_csv(index=False)), "filtered.csv", "text/csv")
    if target == names[0]:
        _, basket_scope = st.session_state["analysis_scope"]
        results = metrics(frame, basket_scope=basket_scope)
        results["filter_scope"] = json.dumps(st.session_state.get("filter_scope", {}), sort_keys=True)
        st.download_button("Download dashboard KPIs", spreadsheet_safe_csv(results.to_csv(index=False)),
                           "dashboard-kpis.csv", "text/csv", help="Uses global filters before table search.")
