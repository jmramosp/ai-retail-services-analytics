# Interactive analytics dashboard

## Run locally

From the repository root, with Python 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dashboard.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local address shown in the terminal. Use **Home → Use sample data** for the bundled synthetic case. **Data Upload** accepts UTF-8 comma-separated CSV files and explicitly selected XLSX sheets. Each file is limited to 20 MiB, the combined upload to 40 MiB, and an expanded XLSX workbook to 100 MiB. Excel formulas use cached cell values.

## Pages

| Page | Workflow |
| --- | --- |
| Home | Activate the sample or navigate to upload, quality and analytics. |
| Data Upload | Select the dataset layout, preview cells and inferred types, map headers and run validation. |
| Data Quality | Inspect counts, validation findings, missing values, duplicates, quarantine and financial reconciliation. Download reports. |
| Executive Overview | Review monetary and order KPIs, trends, geography, item mix and rankings. |
| Sales Performance | Compare revenue and contribution across selected dimensions. |
| Profitability | Compare revenue, cost, gross profit and gross margin, including low-margin segments. |
| Data Explorer | Inspect accepted tables or the analytical fact, select columns, search and export. |

## Input and filter behavior

The related layout uses stores, items, orders and sales lines against the bundled schema, with an explicitly declared transaction currency. The single-table layout requires line and order IDs. Map quantities, prices, costs, discounts, dates, currency and business dimensions to enable their corresponding computations. For example, missing cost prevents gross profit and margin. Mapped identifiers must be stored as text in XLSX. Replace the active dataset only after confirming the new run, and keep the previous result if processing fails.

Year, month, date range and available business dimensions share one filter state across analytical pages. Empty multiselects mean all available values, and resetting restores the default scope. A full default date range keeps undated rows. A narrower range excludes them. The explorer's accepted source tables and the quality page show whole-table results. The explorer's analytical fact and dashboard KPI export use global filters. Searching within the explorer narrows the record export only.

Financial outputs stay separated by transaction currency. Unsupported values appear as unavailable. Service attachment is suppressed when line-level filters could split baskets. Period-over-period revenue growth remains unavailable pending an approved comparable-period policy.

## Architecture and verification

`app.py` registers Streamlit pages and shared filters. Page renderers and UI components consume a session dataset. `services/dashboard_data.py` maps files into the existing Phase 3 configuration, calls `run_pipeline`, and exposes dimensions, filters and metrics to the dashboard. KPI values are calculated by the Phase 3 analytical layer. Plotly receives presentation data derived from those same filtered records.

Uploaded files and pipeline artifacts are temporarily materialized in isolated per-run directories and cleaned up at exit. Only the current session holds the active results and upload previews. Widget changes reuse those results. Full ingestion, profiling and analytics are in memory, so file limits do not establish a production-scale capacity. Local launch binds to loopback and has no production authentication. No LLM or hosted service is involved.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests cover upload and mapping, XLSX sheet selection, failed replacement, session isolation, sample processing, navigation, global filters, and chart and KPI agreement. Dashboard tests require the dashboard dependencies.
