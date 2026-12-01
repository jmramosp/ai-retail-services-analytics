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

## 2026-11-25 — Phase 3.2 ingestion and profiling

- Adopted a JSON source catalog and separate ingestion and profiling modules. Kept source paths configurable and based on the catalog location.
- Used the standard CSV reader to retain original field text and reject ragged records. Used openpyxl in read-only mode for explicit worksheets and preserved the stored cell types.
- Fingerprinted the exact bytes used for parsing. Indexed data records by one-based ordinal and kept descriptive findings separate from Phase 3.3 scoring and validation.
- Reserved a fresh output directory per run. Kept the clean reference outside operational input and recorded reproducible commands in docs/python-pipeline.md.
- Ran nine pytest cases successfully. Profiled 70,440 operational records across four tables. Sales lines had 100 exact repeats, 200 rows belonging to repeated key groups and 100 missing prices. Verified all five raw SHA-256 hashes before and after the run.

## 2026-11-25 — Phase 3.3 data quality validation

- Implemented the data-quality Skill contract with declared field, domain and relationship checks. Recorded exact copies, repeated key membership and conflicting key groups separately.
- Evaluated checks on suitable row populations and preserved blocked and skipped coverage. Used the existing synthetic business rules and kept date bounds available as configuration rather than assuming the observed date coverage is a business limit.
- Verified 14 pytest cases and profiled quality on all 70,440 operational records. Recorded 400 errors, 100 warnings and 200 informational entries, with 500 failed scored evaluations and no blocked checks. The five original file hashes matched before and after execution.

## 2026-11-25 — Phase 3.4 to 3.8 implementation and review

- Partitioned source rows deterministically, audited mappings and value changes, and propagated rejected parent references through repeated validation.
- Built a many-to-one analytical fact. Retained Decimal money values and generated currency-scoped KPIs with metric evidence and unavailable statuses.
- Reconciled source, accepted, duplicate and quarantine counts. Compared accepted line keys and financial inputs with the separate clean fixture and verified original hashes.
- Added reproducibility, data preservation, normalization, relationship, finance and currency tests. The 20-case suite passed. Prepared the pull request draft for review. Git publication requires separate approval.

## Phase 4 — Interactive analytics dashboard

- Implemented seven Streamlit pages using shared filters, Plotly components and a session-local dataset model.
- Adapted CSV and XLSX uploads into the existing Phase 3 configuration and runner. Kept the existing pipeline and source datasets unchanged. Used temporary per-run files, explicit worksheet selection and file limits.
- Preserved accepted data and quality evidence per session. Used Phase 3 metrics for dashboard charts and cards and kept currencies separate. Kept whole-dataset quality counts independent of analytical filters.
- Verified 26 pytest cases including all 20 Phase 3 regressions, CSV and XLSX uploads, related-table references, session isolation, chart and KPI consistency, and seven-page navigation on the synthetic sample. Verified Streamlit loopback startup and all five original SHA-256 hashes.

## 2026-11-25 — Enhancement 4E.2 flexible ingestion

- Preserved the established Retail reader defaults. Added strict decoding, an explicit precedence for encoding suggestions, rectangular delimiter detection and configurable CSV and XLSX header rows.
- Stored resolved settings on the loaded table. Reused the same numeric normalization for profiling, declared validation, cleaning and financial diagnostics while retaining original values for incident evidence.
- Kept the Streamlit controls for the integration checkpoint. Added focused tests for encodings, delimiters, ambiguous and ragged records, locale-sensitive input, leading-zero identifiers and multiple worksheets.
- Verified 34 pytest cases. Retail KPI and reconciliation files matched the Phase 3 baseline byte for byte and all five original source hashes were unchanged.

## 2026-11-25 — Flexible ingestion enhancement 4E.3 to 4E.8

- Added a sixth Skill and a runtime metadata contract. Kept observed, inferred and user-confirmed fields distinct. Captured header mappings, typed views, configured Retail joins and derived measure inputs.
- Reused the shared reader in both session workflows and left Retail business rules in the existing analytical pipeline. Generic tables remain independent, and numerical aggregation requires unit compatibility.
- Added generic charting, quality and exploration pages, metadata editing and CSV, XLSX and JSON export. Scoped all active upload data and confirmations to the session.
- Passed 46 tests, including Retail dashboard regressions, generic multi-sheet inputs, currency isolation, metadata exports and session navigation. Retail KPI and reconciliation outputs matched the Phase 3 baseline byte for byte. All five raw source hashes were unchanged. Verified the Skill manifest and linked reference with local structural checks.

## 2026-11-30 — 4R.2 Retail mapping contract

- Reused the existing Retail schemas as the source of canonical fields. Prioritized exact names and added conservative aliases scoped to available target fields. Left conflicting aliases for manual selection.
- Separated required schema fields from KPI dependencies in the upload page. Retained the existing formula and transaction currency policies.
- Documented the two Retail layouts and added regression cases for cross-language aliases, total-versus-unit price semantics, ambiguity and KPI coverage.
- Passed all 49 automated tests, including the 46 existing regression cases and three new mapping and coverage tests.

## 4R.3 — Automated Retail upload flow

- Reused the existing pipeline and dataset services. Added an activation boundary so optional metric failures remain visible while zero accepted lines prevent replacement.
- Navigated successful uploads directly to the executive view. Retained the active dataset and filters if processing fails.
- Added versioned mapping profiles with explicit import and download. Restored reader and mapping defaults with a session revision so the user can review them against current uploads.
- Added an automated Streamlit upload-to-dashboard and failed replacement test. Made empty validation masks explicitly boolean for Pandas forward compatibility.
- Passed all 51 automated tests. Verified portable profile validation, explicit upload, navigation to the executive view, a reconciled EUR 20 result, and active dataset preservation after a rejected upload.

## 4R.4 — Unified Executive Dashboard

- Consolidated five business views into one dashboard while retaining standalone sales and profitability entry points for the upcoming navigation checkpoint.
- Used the same filtered fact for all sections. Reused the existing Decimal KPI and chart functions for business highlights and ranked results by currency.
- Added calendar-period grouping for dated rows and documented excluded undated lines. Left unsupported growth and sold-unit counts unavailable until their business rules are approved.
- Passed all 52 automated tests. Verified navigation to the unified dashboard, all five views, shared country filters, separate EUR and GBP totals, and the plotted quarter label.

## 4R.5 — Retail-first navigation

- Kept Home, Data Upload and Executive Dashboard as primary destinations. Grouped Retail management and Generic tools separately.
- Added explicit Generic dictionary and lineage routes. Kept the legacy sales and profitability URLs registered but hidden from the menu.
- Preserved Retail filters while visiting the advanced workspace. Kept the active datasets and metadata scoped to their respective workflows.
- Passed three focused Streamlit tests covering Generic navigation and session isolation, Retail upload and replacement, and preservation of Retail filters when returning from Advanced Analytics.

## 4R.6 — Regression and public-release readiness

- Reviewed tracked paths and reachable local Git history using filename and recognizable credential-pattern checks without printing matched values.
- Found one distinct non-noreply author address and a simulated Windows path in a test fixture. Found no matching tracked credential patterns, environment files or run output files. Kept visibility and history unchanged.
- Documented session and temporary-file handling, and distinguished aggregate review artifacts from exports containing source values, metadata or diagnostic paths.
- Passed all 52 pytest cases. Verified byte-identical Retail KPI and reconciliation files against the Phase 3 baseline and matched all five documented source SHA-256 digests before and after the run.

## 2026-12-01 — v1.0.0 release preparation

- Reconstructed the requested blue and yellow design after checking reachable Git history for visual assets. Kept the analytical pipeline and six Skills intact.
- Verified 52 tests, identical Retail KPI and reconciliation output, five source hashes and local Streamlit startup. Corrected the historical operational record counts to 70,440 input and 69,940 accepted.
- Exercised seven pages and the upload error state in isolated Edge and checked a 390 px viewport. Kept the actual screenshot evidence and recorded limitations.
- Consolidated Cloud runtime dependencies, added the public demonstration upload notice, and documented licensing and metadata checks. External deployment and publication remain pending approval.

## Final v1.0.0 UX refinement

- Kept the existing release branch and processing path. Added one Advanced Settings index and hid its child routes from the primary menu while preserving direct access and session isolation.
- Reduced executive header spacing without changing the blue and yellow palette, analytics, permissions or validation warnings.
- Passed 52 pytest cases and verified the four menu items, advanced links, automatic processing and narrow rendering in Edge. Updated the release screenshots.

## Final v1.0.0 audit remediation

- Balanced the blue header with more internal space, a separate context line and no heading anchor. Kept uploaded context as plain text.
- Reworked the README as a business case study and updated AGENTS.md to reflect the completed architecture and six Skills.
- Added read-only Ubuntu CI with a Streamlit health smoke check and neutralized formula-like values in browser CSV exports. Preserved original data, pipeline files and calculations.
- Reviewed author and committer privacy and documented MIT as a proposal. Left licensing, Git history, visibility and deployment unchanged.

- Verified 53 local tests, a successful Ubuntu CI run, unchanged Retail artifacts and input hashes, 29 internal documentation links and final before/after screenshots.

## Release licensing and Git identity

- Applied the owner's MIT approval to their code and documentation. Kept the supplied data bundle, screenshot images and third-party material outside the grant pending asset-specific confirmation.
- Reviewed the generator, its accompanying README and the screenshot evidence. Recorded the outstanding asset permissions in the security review and publication checklist.
- Configured the verified GitHub noreply address in the release clone. Existing commit metadata remains in Git history.

## Post-release maintenance

- Verified the public GitHub release and kept its tag intact. Recorded the owner-supplied Streamlit URL and asset redistribution authorization.
- Aligned the Codespaces image with Python 3.12 and restored Streamlit's default CORS and XSRF protections. The Microsoft registry serves the selected image, and the installed Streamlit runtime reports both defaults as enabled.
- Used the owner's independence and synthetic-data notice verbatim on Home and in the README.
- Verified the hosted workflow in Edge with a two-row synthetic CSV. The dashboard opened after processing, the country filter changed revenue as expected, and all five Advanced Settings destinations opened. Local Python 3.12 checks passed, including pip check, pytest (53 tests) and the Streamlit health smoke test.
