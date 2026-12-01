"""Entry point for the local Streamlit dashboard."""
import pandas as pd
import streamlit as st

from components.dashboard_ui import render_filters
from components.release_style import apply_release_style

st.set_page_config(page_title="Retail & Services Analytics", layout="wide")
apply_release_style()
pages = {
    "home": st.Page("app_pages/home.py", title="Home", default=True),
    "upload": st.Page("app_pages/upload.py", title="Data Upload"),
    "executive": st.Page("app_pages/executive.py", title="Executive Dashboard"),
    "advanced": st.Page("app_pages/advanced_settings.py", title="Advanced Settings"),
    "quality": st.Page("app_pages/quality.py", title="Data Quality", visibility="hidden"),
    "dictionary": st.Page("app_pages/data_dictionary.py", title="Data Dictionary", visibility="hidden"),
    "lineage": st.Page("app_pages/data_lineage.py", title="Data Lineage", visibility="hidden"),
    "explorer": st.Page("app_pages/explorer.py", title="Data Explorer", visibility="hidden"),
    "generic_upload": st.Page("app_pages/generic_upload.py", title="Generic Data Upload", visibility="hidden"),
    "generic_quality": st.Page("app_pages/generic_quality.py", title="Generic Data Quality", visibility="hidden"),
    "generic_explorer": st.Page("app_pages/generic_explorer.py", title="Generic Data Explorer", visibility="hidden"),
    "generic_charts": st.Page("app_pages/chart_builder.py", title="Dynamic Chart Builder", visibility="hidden"),
    "generic_dictionary": st.Page("app_pages/generic_dictionary.py", title="Generic Data Dictionary", visibility="hidden"),
    "generic_lineage": st.Page("app_pages/generic_lineage.py", title="Generic Data Lineage", visibility="hidden"),
    "sales": st.Page("app_pages/sales.py", title="Sales Performance", visibility="hidden"),
    "profit": st.Page("app_pages/profitability.py", title="Profitability", visibility="hidden"),
}
st.session_state["navigation"] = pages
advanced = [page for key, page in pages.items() if key.startswith("generic_")]
page = st.navigation(list(pages.values()))
dataset = st.session_state.get("dataset")
if page in advanced or page == pages["advanced"]:
    # Keep Retail widget values when those widgets are absent from advanced pages.
    for key in list(st.session_state):
        if key.startswith("filter:"):
            st.session_state[key] = st.session_state[key]
    st.session_state["analysis_scope"] = (pd.DataFrame(), True)
else:
    st.session_state["analysis_scope"] = (
        render_filters(dataset) if dataset is not None else (pd.DataFrame(), True)
    )
page.run()
