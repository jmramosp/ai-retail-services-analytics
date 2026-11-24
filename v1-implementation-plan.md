# V1.0 implementation plan

## Entry criteria

1. Completed in Phase 1. Received and profiled the original CSVs.
2. Completed in Phase 1. Documented the schema, joins and Mermaid entity-relationship diagram.
3. Obtain project owner approval to begin V1.0 implementation.

## Implementation sequence

1. Configure a reproducible local Python environment and pin the Pandas dependencies. Document installation and execution.
2. Build reusable CSV loading and validation around the verified schemas. Check required columns, types, nullability, key uniqueness and reference integrity. Keep raw inputs immutable, quarantine invalid rows, and deduplicate exact repeats. Fail or quarantine conflicting identifiers with an explicit policy. Use the clean file for validation only.
3. Agree on analytical questions and metric definitions based on available grain, units and currency. Implement the approved analyses as reusable Pandas functions with a documented local entry point.
4. Create reusable AI Skills for the approved workflows. Specify inputs, invocation steps, validation prerequisites and output formats. Require computed evidence for reported figures.
5. Test representative inputs, schema drift, key violations and join expansion. Verify that a clean checkout can reproduce outputs locally with the same inputs and that raw file checksums remain unchanged.
6. Update the README, development log and changelog with reproducibility instructions and known limitations. Prepare the local V1.0 release for review.

## Acceptance criteria

- A clean checkout can run the documented validation and analysis workflow locally.
- Calculations trace to verified columns, source grain and documented metric definitions.
- Skills can repeat the same workflow and cite its computed evidence.
- Raw CSVs match their intake checksums.
- The README identifies the data as synthetic and the project as unaffiliated with IKEA.

SQL and DuckDB, a custom MCP server, Power BI and an analytics agent belong to later roadmap versions.

