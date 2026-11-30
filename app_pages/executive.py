import streamlit as st

from app_pages.dashboard import executive_dashboard

executive_dashboard(*st.session_state["analysis_scope"])
