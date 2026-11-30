---
name: data-dictionary
description: Generate, validate or maintain dataset and column dictionaries, including source metadata, user-confirmed definitions and evidence-backed lineage.
---

## Workflow

1. Identify the dataset, worksheet and effective reader settings. Reuse profiling evidence and distinguish stored types from logical type candidates and actual output types.
2. Record original headers, positions, source identifiers and fingerprints. Keep source systems unknown until confirmed. Report candidate keys separately from configured or confirmed keys.
3. Capture executed mappings, conversions, joins, derivations and aggregations using [the metadata contract](../../../docs/metadata.md). Cite their actual inputs, source columns, operation and output type. Leave unknown steps unspecified.
4. Accept business descriptions, units, currencies, rules and confirmations from the user. Preserve inferred and observed evidence when updating those fields.
5. Validate identifiers, column uniqueness, counts and lineage references. Export structured JSON, CSV or XLSX as requested. Use the Python functions when the dataset is available locally.

Avoid exporting sample values by default. Use base filenames and worksheet names, with no personal paths or external services. A uniqueness candidate does not prove a primary key, and matching column names do not prove a foreign key.

Example: `$data-dictionary Generate a dictionary for the Orders sheet, record the source system as unknown, and export JSON for review.`
