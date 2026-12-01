"""Neutralize spreadsheet formula prefixes in user-facing CSV exports."""
import csv
from decimal import Decimal, InvalidOperation
from io import StringIO


def spreadsheet_safe_csv(content: str | bytes) -> bytes:
    """Escape formula-like cells while preserving signed finite numbers."""
    text = content.decode("utf-8-sig") if isinstance(content, bytes) else content
    output = StringIO(newline="")
    writer = csv.writer(output)
    for row in csv.reader(StringIO(text, newline="")):
        writer.writerow([_safe_cell(value) for value in row])
    return output.getvalue().encode("utf-8")


def _safe_cell(value: str) -> str:
    trimmed = value.lstrip()
    if not trimmed.startswith(("=", "+", "-", "@")) and not value.startswith(("\t", "\r", "\n")):
        return value
    if trimmed.startswith(("+", "-")) and trimmed == value:
        try:
            if Decimal(value).is_finite():
                return value
        except InvalidOperation:
            pass
    return "'" + value
