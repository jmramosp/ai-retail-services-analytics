# v1.0.0 proposed release notes

Retail & Services Analytics turns compatible source files into validated executive views using deterministic Python processing. It retains the six repository Skills and the secondary Generic workspace.

- Upload flexible CSV or XLSX, map headers, review field coverage and reuse mapping profiles.
- Run validation, cleaning and reconciliation automatically, then open a currency-aware Executive Dashboard.
- Explore Retail KPIs, sales, profitability, products, stores and calendar periods. Review quality, dictionary and lineage under Advanced Settings.
- Use the reconstructed blue and yellow design, with an explicit public-demo upload warning.
- Launch locally or follow the Community Cloud checklist after approval.

## Scope and known limitations

The release preserves existing metrics. Year-over-year growth and units sold require approved business policies. Spreadsheet uploads need rectangular records, and cached values are used for Excel formulas. Legacy encoding detection can require confirmation. Detailed artifacts can contain original values. There is no runtime LLM, MCP service, production authentication or hosted deployment in this release preparation.

## Publication checklist

- Approve and merge the final PR.
- Review historical Git author and committer metadata before making the repository public.
- MIT is approved for the owner's code and documentation. Confirm public redistribution permission for the supplied synthetic CSVs, generator and screenshots before publishing them in a public release or hosted demo. See the [redistribution review](SECURITY-REVIEW.md#redistribution-review). Dependencies retain their respective licenses.
- Authorize repository visibility separately if desired.
- Create tag `v1.0.0` on the approved merge and publish these notes as a GitHub Release.
- Approve Community Cloud deployment, then smoke-test the hosted demo.
