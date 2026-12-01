"""Index the existing advanced tools without changing their routes."""
import streamlit as st

from components.release_style import release_header

release_header("Advanced Settings", "Review Retail data or explore independent datasets.")
pages = st.session_state["navigation"]
with st.container():
    st.subheader("Retail data")
    for key in ("quality", "dictionary", "lineage", "explorer"):
        st.page_link(pages[key])
    st.subheader("Generic Analytics")
    for key in ("generic_upload", "generic_quality", "generic_explorer", "generic_charts",
                "generic_dictionary", "generic_lineage"):
        st.page_link(pages[key])
