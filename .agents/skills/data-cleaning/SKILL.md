---
name: data-cleaning
description: Standardize and clean CSV or Excel tables using configurable mappings, explicit repair rules, quarantine and an audit trail.
---

## Activation and inputs

Use when asked to prepare analysis-ready tables. Accept CSV or Excel sheet inputs, output directory, optional quality report, source-to-canonical mapping, locale, types, key and business rules. A requested required field without a mapping blocks dependent operations.

## Workflow

1. Fingerprint inputs and preserve all originals. Normalize headers deterministically (trim and use lowercase snake case by default) and apply explicit aliases. Stop on ambiguous or colliding names. Retain source row identifiers and original values for audit.
2. Convert types using declared date, number, boolean and currency formats. Preserve identifier strings. Resolve each missing field by configured policy: retain allowed nulls, apply a justified documented default, or quarantine if required. Treat parse failures separately from source blanks.
3. Validate candidate rows against required values and domain rules. Keep the first source occurrence of an exact duplicate by default and log later copies. For conflicting records sharing a key, quarantine the whole group unless an explicit deterministic resolution rule applies. Check foreign keys against the accepted parent tables after cleaning and propagate parent exclusions to affected children.
4. Write accepted rows, removed duplicates, quarantine and transformation evidence to the chosen output directory. Record every changed field or excluded row with source locator, reason, rule and action. Retain all applicable reason codes under one disposition per input row.
5. Verify input rows = accepted + duplicate removals + quarantined, accepted keys and foreign keys satisfy applicable rules, and source checksums still match. Stop before overwriting input or an existing output without permission.

Use the [integration contract](../../../docs/skill-workflow.md) for shared outputs. A quality report is optional and should match current input checksums and configuration if reused. A clean reference fixture may be used for validation when explicitly designated.

## Example

`$data-cleaning Clean transactions.csv using Order Number as order_id and Item Qty as quantity. Quarantine invalid quantities and write the audit to outputs/transactions-clean.`
