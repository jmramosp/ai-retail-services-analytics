"""Entry point for the local Streamlit dashboard."""
import pandas as pd
import streamlit as st

from components.dashboard_ui import render_filters

st.set_page_config(page_title="Retail & Services Analytics", layout="wide")
dataset = st.session_state.get("dataset")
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
st.session_state["navigation"] = pages
st.navigation(list(pages.values())).run()
