"""Reader widgets shared by Retail and Generic uploads."""
from dataclasses import replace

import streamlit as st


def reader_controls(upload, key, *, use_saved=False):
    with st.expander("Reader settings"):
        header = st.number_input("Header row", min_value=1, max_value=100000, value=upload.header_row, key=f"{key}:row")
        encoding, delimiter = upload.encoding, upload.delimiter
        if upload.suffix() == ".csv":
            if not use_saved:
                encoding = delimiter = "auto"
            encodings = ["auto", "utf-8", "utf-8-sig", "cp1252", "latin-1"]
            encoding = st.selectbox("CSV encoding", encodings,
                                    index=encodings.index("cp1252" if encoding == "windows-1252" else encoding),
                                    key=f"{key}:encoding")
            names = {"auto": "Automatic", ",": "Comma", ";": "Semicolon", "\t": "Tab", "|": "Pipe"}
            delimiter = st.selectbox("CSV delimiter", list(names), index=list(names).index(delimiter), format_func=names.get, key=f"{key}:delimiter")
        decimal = st.selectbox("Decimal separator", [".", ","], index=[".", ","].index(upload.decimal_separator), key=f"{key}:decimal")
        separators = [None, ".", ",", " ", "\u00a0", "\u202f", "'"]
        thousands = st.selectbox("Thousands separator", separators, index=separators.index(upload.thousands_separator),
                                 format_func=lambda value: {
                                     None: "None", " ": "Space", "\u00a0": "Nonbreaking space",
                                     "\u202f": "Narrow nonbreaking space"}.get(value, value),
                                 key=f"{key}:thousands")
    return replace(upload, encoding=encoding, delimiter=delimiter, header_row=int(header),
                   decimal_separator=decimal, thousands_separator=thousands)
