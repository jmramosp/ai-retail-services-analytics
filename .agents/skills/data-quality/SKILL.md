---
name: data-quality
description: Profile CSV or Excel datasets, detect candidate schemas, and report data quality, business rule violations and key integrity.
---

## Activation and inputs

Use for profiling or validation of a single table or related tables. Ask for source paths or workbook sheets, target grain, semantic column mappings and any declared keys and rules. In discovery mode, report candidate types and keys with evidence. Accept unknown optional fields and use a separate output directory.

## Workflow

1. Read inputs without modifying them. Record checksums, parser settings, header names, row counts and input grain. Preserve identifier strings and distinguish blank tokens, parse rejects and actual zeroes.
2. Profile each column for completeness, inferred type and representative values. Check declared required columns and types. Keep inference separate from confirmation.
3. Count exact repeat rows beyond the first and all occurrences of duplicate key groups separately. Check primary keys for nulls and uniqueness, including composite keys. Check each foreign key against a validated parent key. Distinguish allowed null foreign keys, forbidden nulls and orphans.
4. Apply configured domain rules. For retail sales, typical rules include finite nonnegative prices, positive integral quantities and fractional discounts in [0, 1], with explicitly approved exceptions for returns, zero-price lines or other conventions.
5. Emit the quality report and issues ledger defined in the optional [integration contract](../../../docs/skill-workflow.md). Record the denominator, affected rows and execution status per rule.

## Scoring and validation

For each score-eligible configured row check, record eligible rows and passing rows. Score = 100 × sum(passing rows) / sum(eligible rows) across evaluated checks. Use equal weight per evaluated row-check pair. Included checks must be declared up front. Exclude skipped, zero-denominator, file-level and informational checks and report their coverage separately. A row failing two rules contributes two failed evaluations. Return unavailable if the denominator is zero or a required scoring check cannot run. Report blocking failures independently of the score.

If the file is unreadable, report parser failure and avoid scoring partial input as complete. If a required column or parent table is absent, mark dependent checks blocked. Verify pass + fail = eligible for each evaluated rule and reconcile record-level findings and table counts.

## Example

`$data-quality Profile inventory.xlsx, sheet Stock, with SKU mapped to item_id. Validate uniqueness by warehouse and SKU and report to outputs/stock-audit.`
