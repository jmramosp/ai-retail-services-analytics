# Skill workflow and integration contracts

Each Skill can run independently with its own inputs and output directory. The artifact names and fields below define the V1.0 design for interoperable runs. Standalone Skills may accept equivalent CSV or Excel evidence when meaning and provenance can be verified.

```mermaid
flowchart LR
    A[CSV or Excel inputs and mapping] --> Q[Data quality]
    A --> C[Data cleaning]
    Q -. Quality evidence .-> C
    C --> R[Retail analytics]
    R --> E[Executive report]
    Q --> E
    C --> E
    V[Verified repository and validation evidence] --> G[GitHub documentation]
    E -. Optional verified findings .-> G
```

## Common inputs

Specify a source path, optional sheet, logical table name and grain for each table. Provide source-to-canonical mappings, required and optional fields, parser options, logical types, null policies, keys, relationship cardinalities, business rules and reporting currency assumptions as applicable. A standalone input can omit irrelevant fields. Unmapped required inputs block dependent work. Preserve original bytes and place outputs in a caller-selected directory outside source paths.

Each structured run has a UTF-8 `manifest.json` with contract_version, run_id, skill, status (complete, partial or blocked), source paths and SHA-256 fingerprints, normalized configuration, upstream run IDs where applicable, and an artifact inventory. CSV artifacts use headers and data types described in the manifest. Source row locators consist of table, optional sheet and one-based data-record ordinal after the header. Serialize missing measurements as blank in CSV or null in JSON, with an explicit status and reason when needed.

| Producer | Outputs | Consumer |
| --- | --- | --- |
| Data quality | `quality-summary.json` with table counts, candidate and declared schemas, score and coverage. `quality-checks.csv` with table, rule_id, severity, status, eligible, passed, failed and reason. `quality-issues.csv` with source locator, rule_id and affected fields. | Cleaning optionally verifies matching source/configuration. Executive reporting uses exclusions and check coverage. |
| Data cleaning | `accepted/<table>.csv`, `duplicates/<table>.csv`, `quarantine/<table>.csv`, and `transformations.csv` with source locator, disposition, field, old/new values and rule IDs. Manifest records reconciled counts per table. | Analytics consumes accepted rows and scope. Executive reporting uses exclusions and their rationale. |
| Retail analytics | `kpis.csv` with evidence_id, metric_id, value, unit, currency, period, grouping, filter scope, numerator, denominator, status and reason where applicable. `analytics-summary.md` records coverage, reconciliation and assumptions. | Executive reporting consumes supported KPI values and evidence links. |
| Executive report | `executive-report.md` with verified findings, interpretations, recommendations and evidence references. | GitHub documentation may cite approved, verified project findings. |
| GitHub documentation | `README.md` in the requested draft directory or approved repository path. | Portfolio readers. |

## Future Python interface

Implement local Pandas entry points around typed configuration and result objects. A loader should expose common logical tables for CSV and explicitly selected Excel sheets. Preserve leading zeroes, parse dates and decimals with explicit formats, and keep source row locators. Validate configuration and required relationship cardinalities before dependent computation. Use stable rule and metric identifiers across CSV, JSON, CLI and dashboard. Publish complete output files only after reconciliation and preserve error details in a blocked manifest. Test no overwrites, source hashes, parsing failures, split currencies, zero denominators and join expansion.

## Example sequence

1. Profile raw sales lines, orders, items and stores from `data/raw/` using the Phase 1 schema.
2. Clean the raw lines in a separate run directory, using explicit duplicate and quarantine rules. Use the provided clean baseline only for validation.
3. Compute eligible EUR KPIs from accepted rows and validated dimensions. Compare monthly revenue only for comparable periods and preserve order eligibility for attachment.
4. Draft an executive report using the KPI evidence, quality findings and cleaning reconciliation. Draft GitHub documentation from verified repository evidence.

This example is an invocation design. Python pipeline and dashboard behavior remain planned.
