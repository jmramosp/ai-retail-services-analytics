"""Generic ingestion and dictionary assembly for a session."""
from dataclasses import dataclass, replace
from pathlib import Path
from tempfile import TemporaryDirectory

from src.analytics.generic import typed_view
from src.ingestion.data_loader import LoadedTable, load_table, normalize_header
from src.metadata.dictionary import DataDictionary, LineageStep, generate_dictionary
from src.profiling.data_profiler import profile_table

from services.dashboard_data import Upload


@dataclass
class GenericDataset:
    table: LoadedTable
    profile: dict
    dictionary: DataDictionary

    def frame(self):
        types = {column.standardized_name: column.confirmed_type or column.inferred_type or "text"
                 for column in self.dictionary.columns}
        return typed_view(self.table, types)

    def processed_dictionary(self):
        frame = self.frame()
        columns = []
        for c in self.dictionary.columns:
            kind = c.confirmed_type or c.inferred_type or "text"
            dtype = str(frame[c.standardized_name].dtype)
            valid = frame[c.standardized_name].notna().sum()
            rejected = self.dictionary.rows - c.null_count - valid
            columns.append(replace(c, processed_type=dtype, warnings=(
                c.warnings + (f"{rejected} values could not be converted",) if rejected > 0 else c.warnings),
                lineage=(*c.lineage, LineageStep("typed_view", (f"{c.dataset_name}.{c.source_column}",),
                                                f"Interpret values as {kind}.", dtype))))
        return replace(self.dictionary, columns=tuple(columns))


def load_generic(upload: Upload, name: str) -> GenericDataset:
    """Load one file or worksheet through the same parser used for preview."""
    with TemporaryDirectory(prefix="generic-analytics-") as directory:
        path = Path(directory) / ("source" + upload.suffix())
        path.write_bytes(upload.content)
        table = load_table(upload.source(name, path, "one uploaded record"))
        aliases = {header: normalize_header(header) for header in table.source_headers}
        if not all(aliases.values()) or len(set(aliases.values())) != len(aliases):
            raise ValueError("Headers collide after standardization. Rename them in the source before loading.")
        table = replace(table, frame=table.frame.rename(columns=aliases))
        profile = profile_table(table)
        profile["source"] = Path(upload.filename.replace("\\", "/")).name
        return GenericDataset(table, profile, generate_dictionary(table, upload.filename, profile=profile))
