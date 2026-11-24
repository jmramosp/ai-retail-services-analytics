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


## 2026-11-24 — Phase 2 reusable Skills

- Created the Skill entry points in Codex's project discovery path, `.agents/skills/`, and retired the empty root Skill placeholder. Each Skill has one manifest. Routed KPI definitions and templates through Skill-local references.
- Designed independent Skill inputs with semantic mapping and optional rule configuration. Defined shared Markdown, CSV and JSON artifacts so future Python code and the dashboard can exchange evidence using the same field definitions.
- Chose a reproducible quality score based on evaluated row-check pairs. Kept coverage and blocking issues visible. Required deterministic dispositions and row reconciliation for cleaning.
- Defined comparable KPI scopes, currency isolation and verified FX prerequisites. Used evidence IDs to connect executive findings to input metrics and quality checks.
- Planned Streamlit and Plotly as local presentation layers over the future Pandas contracts. Phase 2 delivers workflow instructions and specifications.
- The local branch is main with no configured upstream. A read-only Git remote probe failed in this terminal with a Schannel credential error. A read-only connector comparison confirmed that remote main still points to the published Phase 1 commit 62cce74, distinct from local main at 3d1ab2d. Phase 2 remains local pending publication approval.
- The standard Skill validator passed for all five manifests. Verified 18 relative documentation links and all five source checksums. The local Codex app-server discovery probe could not resolve its home directory, so discovery was checked against the documented path and manifest format.
