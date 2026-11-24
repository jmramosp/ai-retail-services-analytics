# Development log

## 2026-11-24 — Phase 1 initialization

- Initialized a local Git repository on `main` because the project directory was outside any existing repository.
- Reserved `data/raw/` for immutable originals, `docs/` for documentation, and `src/`, `tests/` and `skills/` for implementation after approval. Empty directories use `.gitkeep` so Git can track the layout.
- Excluded local caches, virtual environments, credentials, generated data and desktop scratch folders from Git. Kept raw CSVs eligible for tracking after review of the supplied assets.
- Recursive inspection of the project directory found no source files. A wider search under Documents/Codex found only two CSVs in a separate CRM project. Neither was used.
- Left dataset-specific types, keys, granularity and relationships pending until evidence is available. The dictionary defines the evidence to capture and the data model page records the status.
- Deferred dependencies, analytical scripts, tests and Skills until Phase 1 is finished and the owner approves implementation. V1.0 is designed for local execution.

## 2026-11-24 — Source intake and data model

- Preserved all five CSVs in data/raw and retained the supplied README and generator in data/source for provenance. Reviewed the generator as source text. Profiled the CSVs directly without running the generator.
- Used a local read-only intake check for parsing, nulls, exact duplicates, key uniqueness, orphan counts and field ranges. Verified extracted and repository copies using SHA-256. Git attributes disable line-ending normalization for the preserved files.
- Documented raw line_id as a logical key with duplicate physical rows. Modeled the item relationship as intended and recorded the 100 observed orphans. Recorded actual and intended cardinalities separately.
- Reserved the baseline for validation. Planned quarantine and deduplication on the raw input so later analyses can account for exclusions.
- Kept Phase 1 limited to documentation, source intake and repository setup. V1.0 implementation remains subject to owner approval.
