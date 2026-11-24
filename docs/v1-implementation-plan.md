# V1.0 implementation plan

## Phase status

1. Phase 1 completed source profiling, the data dictionary and the entity-relationship diagram.
2. Phase 2 defines five reusable Codex Skills and [integration contracts](skill-workflow.md).
3. Begin Phase 3 implementation after project owner approval.

## Implementation sequence

1. Create a reproducible local Python environment and pin Pandas and Excel reader dependencies. Document installation and execution.
2. Implement CSV and Excel ingestion, schema mapping, profiling and cleaning. Check required columns, types, keys, nullability, domain rules and relationship cardinality. Preserve originals, log changes and reconcile accepted rows, exact duplicates and quarantined rows. Use the supplied clean baseline as a validation fixture.
3. Implement approved KPIs as reusable Pandas functions using the metric definitions and stable evidence identifiers. Provide a local entry point and export the documented artifacts.
4. Build a local Streamlit dashboard with Plotly. Keep metric calculation and validation in the shared Python layer.
5. Test representative CSV and Excel inputs, schema drift, key violations, currency handling, missing or zero denominators, joins, re-runs and source checksum preservation. Document verified commands and limitations for release review.

## Planned dashboard

| Capability | Intended behavior |
| --- | --- |
| File upload | Accept CSV and Excel locally, with explicit table and sheet selection. Preserve the uploaded source bytes and isolate run outputs. |
| Schema mapping | Preview headers, declare canonical mappings and required fields, resolve ambiguous columns and surface parse or key errors. |
| Interactive filters | Filter by period, country, store, channel, item type and currency when mapped. Display active scope and preserve consistent KPI denominators. |
| Financial KPIs | Display eligible revenue, cost, gross profit, margin, AOV and supporting order counts. Surface missing inputs and unavailable ratios. Use Plotly for validated comparisons and trends. |
| Data quality monitoring | Display rules, score coverage, duplicates, orphans and quarantine counts for the current run. Show source and configuration fingerprints. |

## Acceptance criteria

- Documented validation and analytics commands work locally from a clean checkout.
- KPI values trace to verified sources, canonical fields, filters and metric definitions.
- Skills consume or produce the documented evidence for repeatable runs.
- Dashboard views agree with exported artifacts at matching filter scope and currency.
- Raw source files match their intake checksums.
- Project documentation identifies synthetic provenance and independence from IKEA.

SQL and DuckDB, a custom MCP server, Power BI and an analytics agent belong to later roadmap versions.
