# Retail dashboard UI specification

This release reconstructs the visual design from the approved blue and yellow specification. No original visual asset was found in the accessible repository history. The preceding implementation used a light teal theme. The release preserves the existing Streamlit layout and analytical contracts.

## Workflow and layout

- Home introduces the local product, the synthetic sample and the upload route.
- Data Upload presents input roles, reader controls, schema mapping and one processing action. Successful uploads open the Executive Dashboard. Rejected uploads leave the previous dataset active.
- Primary navigation shows Home, Data Upload, Executive Dashboard and Advanced Settings. Executive Dashboard shows dataset, date coverage and currency in a compact header. Available filters appear in the sidebar. Financial cards and the quality summary use the active dataset and the existing calculated metrics.
- Overview charts use a two-column grid for monthly revenue and profit, country revenue, product/service mix, stores and category profitability. Detailed sales, profitability, product/store and period views remain available.
- Advanced Settings groups Retail Data Quality, Data Dictionary, Data Lineage and Data Explorer, and links to the secondary Generic workspace. Generic data and metadata remain separate from the Retail session.
- Missing metrics, unselected data, empty filters and processing errors use readable text. Currency groups are separate. Dataset-level quality figures remain whole-dataset totals.

On narrower screens, the host Streamlit navigation may collapse and KPI cards wrap. Chart labels and financial precision depend on the widget and viewport. Use [the design system](DESIGN-SYSTEM.md) and [acceptance criteria](ACCEPTANCE-CRITERIA.md) when changing visual components.
