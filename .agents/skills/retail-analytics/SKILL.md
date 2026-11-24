---
name: retail-analytics
description: Calculate verified retail or service KPIs from transaction data and compare performance by period, item type, country, store or sales channel.
---

## Activation and inputs

Use for retail KPIs or segmentation. Accept validated CSV/Excel data or the cleaning output, a schema mapping, fact grain, keys, reporting period, requested groups, scope and currency policy. Validate standalone inputs for metric-specific requirements before computing. Open the [KPI definitions](references/kpi-definitions.md) for calculation rules.

## Workflow

1. Map source columns to metric inputs and verify grain, required fields, currency and coverage. For related tables, validate many-to-one dimensions before joining, then compare counts and report orphans.
2. Apply requested filters consistently. Keep currency groups separate unless a verified FX policy and applicable rates are supplied. Track missing classifications and excluded rows explicitly.
3. Compute eligible metrics using the reference. Use separate numerator and denominator aggregates for ratios. Keep order counts distinct at the stated grouping grain.
4. Write a KPI table with status and evidence, coverage notes and a summary. Use the [integration contract](../../../docs/skill-workflow.md) for downstream reporting.
5. Reconcile comparable additive totals to detail, verify expected join cardinalities and check ratio and period denominators. Record filters, source fingerprints, units and rounding policy.

If inputs are missing, return unavailable with the specific reason and compute unaffected metrics when valid. Ask for clarification if a consequential business definition is ambiguous. Do not infer taxes, returns, cost, rates or business performance from missing inputs.

## Example

`$retail-analytics Calculate monthly revenue, gross margin and service attachment for a validated Excel sales workbook. Keep currencies separate and save to outputs/retail-kpis.`
