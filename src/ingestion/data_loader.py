"""Read rectangular CSV and XLSX inputs without mutating source values."""
import csv
import hashlib
import io
import re
from dataclasses import dataclass, replace
from zipfile import BadZipFile

import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from src.config import Source

DELIMITERS = (",", ";", "\t", "|")
ENCODINGS = ("utf-8", "utf-8-sig", "cp1252", "windows-1252", "latin-1")


@dataclass
class LoadedTable:
    """Original cell values, resolved reader settings and source ordinals."""

    source: Source
    frame: pd.DataFrame
    sha256: str
    source_headers: tuple[str, ...]
    ingestion_warnings: tuple[str, ...] = ()


def _decode(content: bytes, requested: str) -> tuple[str, str, list[str]]:
    if requested != "auto":
        if requested not in ENCODINGS:
            raise ValueError("Unsupported CSV encoding")
        return content.decode(requested), requested, []
    if content.startswith(b"\xef\xbb\xbf"):
        return content.decode("utf-8-sig"), "utf-8-sig", []
    for encoding in ("utf-8", "cp1252"):
        try:
            text = content.decode(encoding)
        except UnicodeDecodeError:
            continue
        warnings = ["Windows-1252 suggested. Confirm the encoding if the text looks incorrect."] if encoding == "cp1252" else []
        return text, encoding, warnings
    return content.decode("latin-1"), "latin-1", [
        "Latin-1 fallback. Confirm the encoding and inspect control characters."]


def _csv_rows(text: str, delimiter: str, header_row: int) -> list[list[str]]:
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    for _ in range(header_row - 1):
        next(reader, None)
    return list(reader)


def _detect_delimiter(text: str, header_row: int) -> tuple[list[list[str]], str, list[str]]:
    candidates = []
    possible = []
    for delimiter in DELIMITERS:
        try:
            rows = _csv_rows(text, delimiter, header_row)
        except csv.Error:
            continue
        if rows and len(rows[0]) > 1:
            possible.append(delimiter)
            if all(not row or len(row) == len(rows[0]) for row in rows[1:]):
                candidates.append((rows, delimiter))
    if len(candidates) == 1:
        rows, delimiter = candidates[0]
        return rows, delimiter, []
    if candidates or possible:
        raise ValueError("Ambiguous delimiter or inconsistent CSV rows. Select a delimiter explicitly.")
    rows = _csv_rows(text, ",", header_row)
    if rows and len(rows[0]) == 1 and any(char in rows[0][0] for char in DELIMITERS):
        # A quoted single header is valid, but the user should verify its boundary.
        return rows, ",", ["Single-column CSV assumed. Confirm the delimiter."]
    return rows, ",", ["No delimiter found. Single-column CSV assumed."]


def _excel_rows(content: bytes, sheet: str | None, header_row: int) -> list[tuple[object, ...]]:
    workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    try:
        if not sheet or sheet not in workbook.sheetnames:
            raise ValueError(f"Select an existing worksheet from {workbook.sheetnames}")
        rows = workbook[sheet].iter_rows(min_row=header_row, values_only=True)
        header = next(rows, ())
        width = len(header)
        while width and header[width - 1] is None:
            width -= 1
        if not width:
            return []
        result = [header[:width]]
        for ordinal, row in enumerate(rows, start=1):
            if any(value is not None for value in row[width:]):
                raise ValueError(f"Record {ordinal} contains cells beyond the header")
            result.append(row[:width])
        return result
    finally:
        workbook.close()


def load_table(source: Source) -> LoadedTable:
    """Read a source snapshot and return the effective parser configuration."""
    try:
        source.validate_reader()
        content = source.path.read_bytes()
        suffix = source.path.suffix.lower()
        warnings = []
        if suffix == ".csv":
            if source.sheet is not None:
                raise ValueError("CSV sources cannot specify a worksheet")
            decoded, encoding, warnings = _decode(content, source.encoding)
            delimiter = source.delimiter
            if delimiter == "auto":
                rows, delimiter, notices = _detect_delimiter(decoded, source.header_row)
                warnings.extend(notices)
            else:
                rows = _csv_rows(decoded, delimiter, source.header_row)
            source = replace(source, encoding=encoding, delimiter=delimiter)
        elif suffix == ".xlsx":
            rows = _excel_rows(content, source.sheet, source.header_row)
        else:
            raise ValueError(f"Unsupported file extension {suffix!r}")
        if not rows:
            raise ValueError("Missing header")
        headers = tuple(rows[0])
        if any(not isinstance(header, str) or not header.strip() for header in headers):
            raise ValueError("Headers must be nonempty text")
        if len({header.strip() for header in headers}) != len(headers):
            raise ValueError("Duplicate or ambiguous source headers")
        columns = [source.columns.get(header, header) for header in headers]
        if len({column.strip() for column in columns}) != len(columns):
            raise ValueError("Column mapping creates duplicate or ambiguous headers")
        if set(source.columns) - set(headers):
            raise ValueError(f"Mapped source headers missing: {sorted(set(source.columns) - set(headers))}")
        records = []
        for ordinal, row in enumerate(rows[1:], start=1):
            if suffix == ".csv" and not row:
                row = [""] * len(headers)
            if len(row) != len(headers):
                raise ValueError(f"Record {ordinal} has {len(row)} fields, expected {len(headers)}")
            records.append(row)
        frame = pd.DataFrame(records, columns=columns, dtype=object)
        frame.index = pd.RangeIndex(1, len(frame) + 1, name="source_ordinal")
        return LoadedTable(source, frame, hashlib.sha256(content).hexdigest(), headers, tuple(warnings))
    except (OSError, ValueError, KeyError, csv.Error, InvalidFileException, BadZipFile) as exc:
        raise ValueError(f"{source.name} ({source.path.name}): {exc}") from exc


def normalize_header(value: str) -> str:
    """Return the canonical spelling without editing the original header."""
    return re.sub(r"[^\w]+", "_", value.strip()).strip("_").lower()


def numeric_token(value: object, source: Source) -> object:
    """Normalize an explicitly formatted numeric string, preserving native numbers."""
    if not isinstance(value, str) or (source.decimal_separator == "." and source.thousands_separator is None):
        return value
    decimal = re.escape(source.decimal_separator)
    separator = re.escape(source.thousands_separator) if source.thousands_separator else ""
    whole = rf"(?:[0-9]+|[0-9]{{1,3}}(?:{separator}[0-9]{{3}})+)" if separator else r"[0-9]+"
    text = value.strip()
    if not re.fullmatch(rf"[+-]?(?:{whole}(?:{decimal}[0-9]*)?|{decimal}[0-9]+)(?:[eE][+-]?[0-9]+)?", text):
        return None
    if source.thousands_separator:
        text = text.replace(source.thousands_separator, "")
    return text.replace(source.decimal_separator, ".")
