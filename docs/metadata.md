# Data Dictionary and column lineage

Data Dictionary and Data Lineage are available in both analytics modes after a dataset is loaded. The repository Skill defines review procedures. Python generates, validates and exports the metadata locally. No model or external service receives the data.

## Contract 1.0

| Entity | Fields and semantics |
| --- | --- |
| Dataset | Dataset identifier, logical dataset name, source basename and format, worksheet, source type, upload timestamp, record and column counts, source fingerprint, resolved encoding and delimiter, description and source system. Unknown upstream systems use `unknown`. |
| Column | One-based position, original and standardized names, original cell types, inferred logical type, processed type, source filename, source worksheet and source column. |
| Evidence | Observed null counts and percentages, nonnull unique counts, duplicate values beyond their first appearance, applicable numeric bounds and quality warnings. A complete unique column is a primary-key candidate. A configured Retail relationship is recorded as configured. Unknown Generic relationships remain unasserted. |
| Confirmation | User description and provenance, logical type, unit, currency, business rule notes and key status. These complement the observed and inferred fields. Generic analysis can use the confirmed logical type. Retail confirmation describes data and does not override configured business rules. |
| Lineage step | Operation, qualified input columns, calculation logic and output type where known. A qualified derived-column input resolves through the corresponding analytical fact column. A recorded Retail join includes its keys and projected source column. |

The row and null statistics of source dictionaries describe input records. Some statistics are unavailable for the derived Retail fact. The fact's lineage records only evidenced operations. Generic aggregation results expose their input fields, operation, date granularity and output type in the chart builder.

Example step for a derived Retail measure:

```json
{
  "operation": "transform_fact",
  "inputs": ["analytical_fact.quantity", "analytical_fact.unit_price", "analytical_fact.discount"],
  "logic": "Quantity × unit price × (1 − discount).",
  "output_type": "decimal"
}
```

## Export and use

Use **Data Dictionary → Export format** to download CSV, XLSX or structured JSON. Exports omit sample values and absolute local paths. CSV and XLSX serialize nested fields as JSON and escape formula-like metadata strings. Changes to descriptions, rules and confirmations live in the current session. Export if the information needs to be saved.

Use `generate_dictionary`, `confirm_column`, `validate_metadata` and `export_dictionary` in local Python. In Codex, invoke `$data-dictionary` to review or maintain the dictionary using the existing profiling and cleaning evidence. The Skill is guidance, while the Python API is the executable implementation.
