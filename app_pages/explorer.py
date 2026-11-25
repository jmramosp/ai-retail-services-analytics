import streamlit as st

from app_pages.dashboard import explorer

explorer(st.session_state["analysis_scope"][0])
