"""Reader widgets shared by Retail and Generic uploads."""
from dataclasses import replace

import streamlit as st


def reader_controls(upload, key):
    with st.expander("Reader settings"):
        header = st.number_input("Header row", min_value=1, max_value=100000, value=1, key=f"{key}:row")
        encoding, delimiter = upload.encoding, upload.delimiter
        if upload.suffix() == ".csv":
            encoding = st.selectbox("CSV encoding", ["auto", "utf-8", "utf-8-sig", "cp1252", "latin-1"],
                                    key=f"{key}:encoding")
            names = {"auto": "Automatic", ",": "Comma", ";": "Semicolon", "\t": "Tab", "|": "Pipe"}
            delimiter = st.selectbox("CSV delimiter", list(names), format_func=names.get, key=f"{key}:delimiter")
        decimal = st.selectbox("Decimal separator", [".", ","], key=f"{key}:decimal")
        thousands = st.selectbox("Thousands separator", [None, ".", ",", " ", "\u00a0", "\u202f", "'"],
                                 format_func=lambda value: {
                                     None: "None", " ": "Space", "\u00a0": "Nonbreaking space",
                                     "\u202f": "Narrow nonbreaking space"}.get(value, value),
                                 key=f"{key}:thousands")
    return replace(upload, encoding=encoding, delimiter=delimiter, header_row=int(header),
                   decimal_separator=decimal, thousands_separator=thousands)
