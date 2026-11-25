import streamlit as st

from app_pages.dashboard import analysis_page

analysis_page("Executive Overview", *st.session_state["analysis_scope"])
