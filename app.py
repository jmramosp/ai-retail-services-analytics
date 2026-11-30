"""Entry point for the local Streamlit dashboard."""
import pandas as pd
import streamlit as st

from components.dashboard_ui import render_filters

st.set_page_config(page_title="Retail & Services Analytics", layout="wide")
mode = st.sidebar.radio("Analytics mode", ("Retail Analytics", "Generic Analytics"), key="analytics_mode")
dataset = st.session_state.get("dataset") if mode == "Retail Analytics" else None
st.session_state["analysis_scope"] = (
    render_filters(dataset) if dataset is not None else (pd.DataFrame(), True)
)
pages = {
    "home": st.Page("app_pages/home.py", title="Home", default=True),
    "upload": st.Page("app_pages/upload.py", title="Data Upload"),
    "quality": st.Page("app_pages/quality.py", title="Data Quality"),
    "executive": st.Page("app_pages/executive.py", title="Executive Overview"),
    "sales": st.Page("app_pages/sales.py", title="Sales Performance"),
    "profit": st.Page("app_pages/profitability.py", title="Profitability"),
    "explorer": st.Page("app_pages/explorer.py", title="Data Explorer"),
}
if mode == "Generic Analytics":
    pages = {
        "upload": st.Page("app_pages/generic_upload.py", title="Generic Data Upload", default=True),
        "quality": st.Page("app_pages/generic_quality.py", title="Generic Data Quality"),
        "explorer": st.Page("app_pages/generic_explorer.py", title="Generic Data Explorer"),
        "charts": st.Page("app_pages/chart_builder.py", title="Dynamic Chart Builder"),
    }
pages["dictionary"] = st.Page("app_pages/data_dictionary.py", title="Data Dictionary")
pages["lineage"] = st.Page("app_pages/data_lineage.py", title="Data Lineage")
st.session_state["navigation"] = pages
st.navigation(list(pages.values())).run()
