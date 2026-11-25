"""Read the source catalog for an ingestion run."""
import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Source:
    """Describe one physical source and its declared logical schema."""

    name: str
    path: Path
    grain: str
    sheet: str | None = None
    encoding: str = "utf-8-sig"
    delimiter: str = ","
    columns: dict[str, str] = field(default_factory=dict)
    types: dict[str, str] = field(default_factory=dict)
    primary_key: tuple[str, ...] = ()


def load_sources(path: Path) -> list[Source]:
    """Resolve source paths relative to the configuration file."""
    try:
        tables = json.loads(path.read_text(encoding="utf-8-sig"))["tables"]
        if not isinstance(tables, list) or not tables:
            raise ValueError("tables must be a nonempty list")
        sources = []
        for table in tables:
            options = dict(table)
            options["path"] = (path.parent / options["path"]).resolve()
            options["primary_key"] = tuple(options.get("primary_key", ()))
            source = Source(**options)
            if not source.name.strip() or not source.grain.strip():
                raise ValueError("table name and grain must be nonempty")
            if len(source.delimiter) != 1:
                raise ValueError(f"{source.name}: delimiter must be one character")
            for values in (source.columns, source.types):
                if not isinstance(values, dict) or any(
                    not isinstance(k, str) or not isinstance(v, str) or not v.strip()
                    for k, v in values.items()
                ):
                    raise ValueError(f"{source.name}: mappings and types must contain strings")
            sources.append(source)
        if len({source.name for source in sources}) != len(sources):
            raise ValueError("table names must be unique")
        return sources
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ValueError(f"Invalid source configuration {path}: {exc}") from exc
