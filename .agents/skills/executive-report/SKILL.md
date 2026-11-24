---
name: executive-report
description: Create an executive retail or service report from verified KPI and quality evidence, including limitations and evidence-linked recommendations.
---

## Activation and inputs

Use for decision briefs or executive summaries based on documented analysis. Accept audience, period, scope, KPI evidence, optional quality evidence and output directory. Inputs may be reviewable tables in CSV or Excel or structured evidence from earlier Skills. Clarify ambiguous metrics or scope before drawing conclusions.

## Workflow

1. Identify the audience decision and validate evidence provenance, metric definitions, currency and analytical scope. Check duplicate or conflicting metrics and flag unreliable comparisons.
2. Use the [executive report template](references/executive-report-template.md). Cover financial results, products and services, geography and quality only to the extent supported by the inputs.
3. Label verified findings, interpretations and recommendations. Link each quantitative claim to its evidence, and make recommendations conditional on their assumptions. Keep synthetic results framed as simulation findings.
4. Deliver a Markdown report and cite sources or evidence IDs. Mark absent sections unavailable and specify missing evidence. When sources disagree, explain the discrepancy and avoid treating the affected conclusion as verified.
5. Verify every figure, period, comparison and currency against the source. Check that recommendations have a corresponding finding and acknowledge limitations.

## Example

`$executive-report Summarize the verified Q2 KPI and quality files in outputs/q2 for finance leadership. Flag missing cost coverage and write to outputs/q2-brief.`
