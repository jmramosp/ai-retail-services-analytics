"""Generic data workspace and metadata page renderers."""
import hashlib
from dataclasses import asdict, replace

import pandas as pd
import plotly.express as px
import streamlit as st

from app_pages.dashboard import INPUT_ERRORS
from components.reader_controls import reader_controls
from services.safe_exports import spreadsheet_safe_csv
from components.release_style import demo_notice
from services.dashboard_data import MAX_BATCH_BYTES, Upload, preview, worksheet_names
from services.generic_data import load_generic
from src.analytics.generic import AGGREGATIONS, DATE_GRAINS, aggregate_metric
from src.metadata.dictionary import confirm_column, export_dictionary, validate_metadata


def generic_upload():
    st.title("Generic Data Upload")
    demo_notice()
    st.caption("Load independent CSV tables or select multiple worksheets from XLSX workbooks.")
    files = st.file_uploader("Add datasets", type=["csv", "xlsx"], accept_multiple_files=True)
    if sum(file.size for file in files) > MAX_BATCH_BYTES:
        st.error("The combined upload limit is 40 MiB.")
        return
    drafts = {}
    for index, file in enumerate(files):
        upload = Upload(file.name, file.getvalue())
        identity = f"generic:{index}:{hashlib.sha256(upload.content).hexdigest()}"
        try:
            sheets = worksheet_names(upload)
            selected = st.multiselect(f"Worksheets · {file.name}", sheets, key=identity) if sheets else [None]
        except INPUT_ERRORS as exc:
            st.error(f"{file.name}: {exc}")
            continue
        for sheet in selected:
            name = f"{file.name} · {sheet}" if sheet else file.name
            draft = reader_controls(replace(upload, sheet=sheet), f"{identity}:{sheet}")
            if name in drafts:
                st.error(f"Duplicate table name: {name}. Give the uploaded files distinct names.")
                return
            drafts[name] = draft
    draft_key = tuple((name, hashlib.sha256(draft.content).digest(), draft.sheet,
                       tuple(draft.reader_options().items())) for name, draft in drafts.items())
    if st.button("Preview selected tables", disabled=not drafts):
        previews = {}
        for name, draft in drafts.items():
            try:
                previews[name] = preview(draft)
            except INPUT_ERRORS as exc:
                st.error(f"{name}: {exc}")
        st.session_state["generic_previews"] = previews
        st.session_state["generic_preview_inputs"] = draft_key
    if st.session_state.get("generic_preview_inputs") == draft_key:
        for name, (rows, report) in st.session_state.get("generic_previews", {}).items():
            st.subheader(name)
            st.caption(str(report["parser"]))
            for notice in report["ingestion_warnings"]:
                st.warning(notice)
            st.dataframe(rows, hide_index=True)
    previous = st.session_state.get("generic_datasets", {})
    confirmed = not previous or st.checkbox("Replace the active generic datasets after validation")
    if st.button("Load selected tables", disabled=not drafts or not confirmed, type="primary"):
        try:
            loaded = {name: load_generic(draft, name) for name, draft in drafts.items()}
        except INPUT_ERRORS as exc:
            st.error(f"Could not load the selected datasets. {exc}")
            return
        st.session_state["generic_datasets"] = loaded
        st.success(f"Loaded {len(loaded)} independent tables.")


def _selected():
    entries = st.session_state.get("generic_datasets", {})
    if not entries:
        st.info("Load a table in Generic Data Upload to continue.")
        return None
    return entries[st.selectbox("Dataset", list(entries))]


def generic_quality():
    st.title("Generic Data Quality")
    dataset = _selected()
    if dataset is None:
        return
    report = dataset.profile
    for container, label, value in zip(st.columns(3), ("Rows", "Columns", "Exact repeats"),
                                       (report["rows"], report["columns"], report["exact_repeats"])):
        container.metric(label, value)
    columns = []
    distributions = []
    for column, data in report["column_profiles"].items():
        columns.append({"Column": column, "Inferred type": data["candidate_type"],
                        "Missing": data["missing_count"], "Unique": data["distinct_count"],
                        "Mixed numeric values": data["mixed_numeric_values"]})
        if data["numeric_distribution"] and data["candidate_type"] in {"integer", "number"}:
            distributions.append({"Column": column, **data["numeric_distribution"]})
    st.dataframe(columns, hide_index=True)
    if distributions:
        st.subheader("Numeric distributions")
        st.dataframe(distributions, hide_index=True)
    dims = [c["Column"] for c in columns if c["Inferred type"] in {"text", "date"}]
    if dims:
        dimension = st.selectbox("Inspect category or date values", dims)
        counts = dataset.frame()[dimension].value_counts(dropna=False).head(25)
        st.dataframe(counts.rename("Records"))
    safe = {**report, "column_profiles": {name: {k: v for k, v in evidence.items()
                                                if k != "representative_values"}
                                        for name, evidence in report["column_profiles"].items()}}
    st.download_button("Download quality profile", pd.Series(safe).to_json(indent=2),
                       "generic-quality.json", "application/json")


def _filtered(dataset, key):
    frame = dataset.frame()
    choice = st.selectbox("Filter column", [None, *frame], key=f"{key}:filter")
    if choice is not None:
        query = st.text_input("Value contains", key=f"{key}:query")
        if query.strip():
            frame = frame.loc[frame[choice].astype("string").str.contains(
                query, case=False, regex=False, na=False)]
    return frame


def generic_explorer():
    st.title("Generic Data Explorer")
    dataset = _selected()
    if dataset is None:
        return
    frame = _filtered(dataset, "explorer")
    columns = st.multiselect("Visible columns", list(frame), default=list(frame))
    sort = st.selectbox("Sort by", [None, *columns])
    descending = st.checkbox("Descending")
    if sort:
        frame = frame.sort_values(sort, ascending=not descending, kind="stable")
    if not columns or frame.empty:
        st.info("No columns or records match the selection.")
        return
    st.dataframe(frame[columns], hide_index=True)
    st.download_button("Download filtered rows", spreadsheet_safe_csv(frame[columns].to_csv(index=False)),
                       "generic-rows.csv", "text/csv")


def chart_builder():
    st.title("Dynamic Chart Builder")
    dataset = _selected()
    if dataset is None:
        return
    frame = _filtered(dataset, "builder")
    chart = st.selectbox("Chart", ["Bar", "Line", "Scatter", "Histogram", "Box", "Table", "KPI card"])
    if frame.empty:
        st.info("No records match the filter.")
        return
    if chart in {"Scatter", "Histogram", "Box"}:
        numeric = list(frame.select_dtypes(include="number"))
        if not numeric:
            st.info("A numeric column is required.")
            return
        measure = st.selectbox("Numeric measure", numeric)
        if chart == "Scatter":
            x = st.selectbox("Horizontal coordinate", [*numeric, *[name for name in frame
                             if pd.api.types.is_datetime64_any_dtype(frame[name])]])
            st.plotly_chart(px.scatter(frame, x=x, y=measure))
        elif chart == "Histogram":
            st.plotly_chart(px.histogram(frame, x=measure))
        else:
            group = st.selectbox("Group", [None, *frame])
            st.plotly_chart(px.box(frame, x=group, y=measure))
        return
    operation = st.selectbox("Aggregation", AGGREGATIONS, index=1)
    measure = st.selectbox("Measure", [None, *frame], format_func=lambda value: value or "Rows")
    dimensions = () if chart == "KPI card" else tuple(st.multiselect("Dimensions", list(frame)))
    grains = {name: st.selectbox(f"Granularity · {name}", list(DATE_GRAINS), index=1)
              for name in dimensions if pd.api.types.is_datetime64_any_dtype(frame[name])}
    units = st.selectbox("Unit or currency column", [None, *frame])
    confirmed = operation in {"COUNT", "DISTINCT COUNT"} or st.checkbox(
        "Confirm that each result combines compatible units or currency")
    descending = st.checkbox("Sort largest first", value=True)
    if not confirmed:
        st.info("Confirm compatible units or currency to calculate this measure.")
        return
    if chart in {"Bar", "Line"} and not dimensions:
        st.info("Choose a dimension for this chart.")
        return
    try:
        result = aggregate_metric(frame, operation, dataset=dataset.dictionary.dataset_name,
                                  measure=measure, dimensions=dimensions, date_grains=grains,
                                  compatible_units=confirmed, unit_column=units, descending=descending)
    except ValueError as exc:
        st.warning(str(exc))
        return
    data = result.frame
    if chart == "KPI card":
        value = data["value"].iloc[0]
        st.metric(operation, "Unavailable" if pd.isna(value) else f"{value:,}")
    elif chart == "Table":
        st.dataframe(data, hide_index=True)
    else:
        method = px.bar if chart == "Bar" else px.line
        data = data.copy()
        if chart == "Line":
            data = data.sort_values(list(dimensions), kind="stable")
        series_column = "_chart_series"
        while series_column in data:
            series_column = "_" + series_column
        if len(dimensions) > 1:
            data[series_column] = data[list(dimensions[1:])].astype("string").fillna("Missing").agg(" · ".join, axis=1)
        st.plotly_chart(method(data, x=dimensions[0], y="value",
                               color=series_column if series_column in data else None))
    with st.expander("Calculation lineage"):
        st.json(result.lineage)


def _dictionaries(generic):
    if generic:
        return {name: item.processed_dictionary()
                for name, item in st.session_state.get("generic_datasets", {}).items()}
    retail = st.session_state.get("dataset")
    return retail.dictionaries if retail else {}


def dictionary_page(*, lineage=False, generic=False):
    st.title(("Generic " if generic else "") + ("Data Lineage" if lineage else "Data Dictionary"))
    dictionaries = _dictionaries(generic)
    if not dictionaries:
        st.info("Load a dataset in the active analytics mode.")
        return
    name = st.selectbox("Dataset", list(dictionaries))
    dictionary = dictionaries[name]
    st.caption(f"{dictionary.rows:,} rows · {len(dictionary.columns)} columns · Source system: {dictionary.source_system}")
    fields = [c.standardized_name for c in dictionary.columns]
    if not fields:
        return
    selected = st.selectbox("Column", fields)
    column = next(c for c in dictionary.columns if c.standardized_name == selected)
    if lineage:
        if not column.lineage:
            st.info("No verified lineage steps are available.")
        for step in column.lineage:
            st.markdown(f"**{step.operation}**")
            st.write(step.logic)
            st.json(asdict(step))
        return
    st.dataframe([{"Original": c.original_name, "Column": c.standardized_name,
                   "Observed type": c.original_type, "Inferred type": c.inferred_type,
                   "Processed type": c.processed_type, "Confirmed type": c.confirmed_type,
                   "Missing": c.null_count, "Unique": c.unique_count, "Potential PK": c.possible_primary_key,
                   "Status": c.key_status} for c in dictionary.columns], hide_index=True)
    if column.source_file:
        st.caption(f"Source: {column.source_file} · {column.source_worksheet or 'No worksheet'}")
    with st.expander("Column evidence and transformations"):
        st.json(asdict(column))
    with st.form(f"metadata:{dictionary.dataset_id}:{selected}"):
        description = st.text_area("Business description", column.business_description)
        choices = ["", "text", "integer", "number", "date", "boolean"]
        kind = st.selectbox("Confirmed logical type", choices, index=choices.index(column.confirmed_type or ""))
        unit = st.text_input("Unit", column.unit)
        currency = st.text_input("Currency", column.currency)
        rules = st.text_area("Business rules", column.business_rules)
        key_status = st.selectbox("Key confirmation", [None, "confirmed primary key",
                                                       "confirmed foreign key", "unconfirmed"],
                                  index=[None, "confirmed primary key", "confirmed foreign key",
                                         "unconfirmed"].index(column.key_status)
                                  if column.key_status.startswith("confirmed") else 0)
        dataset_description = st.text_area("Dataset description", dictionary.description)
        source = st.text_input("Known source system", "" if dictionary.source_system == "unknown" else dictionary.source_system)
        if st.form_submit_button("Save confirmed metadata"):
            try:
                stored = st.session_state["generic_datasets"][name].dictionary if generic else dictionary
                result = confirm_column(stored, selected, description=description, logical_type=kind,
                                        unit=unit, currency=currency, business_rules=rules, key_status=key_status)
                result = replace(result, description=dataset_description.strip(), source_system=source.strip() or "unknown")
                validate_metadata(result)
                if generic:
                    st.session_state["generic_datasets"][name].dictionary = result
                else:
                    st.session_state["dataset"].dictionaries[name] = result
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    format = st.selectbox("Export format", ["json", "csv", "xlsx"])
    st.download_button("Download data dictionary", export_dictionary(dictionary, format),
                       f"data-dictionary.{format}")
