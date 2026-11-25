"""Load CSV and XLSX inputs without applying analytical type conversions."""
import csv
import hashlib
import io
from dataclasses import dataclass

import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from zipfile import BadZipFile

from src.config import Source


@dataclass
class LoadedTable:
    """Raw cells, source-side metadata and one-based record ordinals."""

    source: Source
    frame: pd.DataFrame
    sha256: str
    source_headers: tuple[str, ...]


def _excel_rows(content: bytes, sheet: str | None) -> list[tuple[object, ...]]:
    workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    try:
        if not sheet or sheet not in workbook.sheetnames:
            raise ValueError(f"Select an existing worksheet from {workbook.sheetnames}")
        return list(workbook[sheet].values)
    finally:
        workbook.close()


def load_table(source: Source) -> LoadedTable:
    """Read a source snapshot and index rows by their data-record ordinal."""
    try:
        content = source.path.read_bytes()
        suffix = source.path.suffix.lower()
        if suffix == ".csv":
            if source.sheet is not None:
                raise ValueError("CSV sources cannot specify a worksheet")
            stream = io.StringIO(content.decode(source.encoding), newline="")
            rows = list(csv.reader(stream, delimiter=source.delimiter, strict=True))
        elif suffix == ".xlsx":
            rows = _excel_rows(content, source.sheet)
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
        return LoadedTable(source, frame, hashlib.sha256(content).hexdigest(), headers)
    except (OSError, ValueError, KeyError, csv.Error, InvalidFileException, BadZipFile) as exc:
        raise ValueError(f"{source.name} ({source.path}): {exc}") from exc
