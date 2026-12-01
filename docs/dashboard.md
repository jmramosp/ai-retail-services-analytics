# Interactive analytics dashboard

## Run locally

From the repository root, with Python 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dashboard.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open the local address shown in the terminal. Use **Home → Use sample data** for the bundled synthetic case. **Data Upload** accepts configurable CSV formats and explicitly selected XLSX sheets. Each file is limited to 20 MiB, the combined upload to 40 MiB, and an expanded XLSX workbook to 100 MiB. Excel formulas use cached cell values.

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

## Retail and Generic Analytics

Retail is the primary workflow. Open **Advanced Settings** and choose a tool under **Generic Analytics** to use the domain-neutral workspace. Retail and Generic pages retain separate active datasets during the session.

**Advanced Settings** offers Retail data quality, dictionary, lineage and explorer links, followed by Generic upload, quality, explorer, charts, dictionary and lineage. Retail filters are preserved when visiting advanced pages. Both upload workflows use the shared reader options: encoding, delimiter, header row and numeric locale. XLSX uses explicit worksheet selection. In Generic mode, select multiple sheets or files to load each rectangle as an independent table. Export the Data Dictionary when you need to retain descriptions and confirmations. See [Data Dictionary and column lineage](metadata.md) for the schema and export policy.

**Generic Data Quality** shows profiles, exact duplicates, missing and distinct values, numeric distributions and category or date counts. **Generic Data Explorer** provides column selection, text filters, sorting and CSV export. **Dynamic Chart Builder** accepts bar, line, scatter, histogram, box, table and KPI-card displays. Grouped charts and KPI cards support sum, count, distinct count, average, minimum, maximum and median. Use date granularity on date dimensions. For numerical aggregates, confirm compatible units and optionally select a currency or unit column. Mixed units must be grouped separately and rows without unit labels cannot enter that aggregate. Generic analysis applies no Retail business rules or inferred joins.

The loader expects rectangular data and one header row per table. There is no macro execution, external transfer or persistent upload storage. Original files are untouched. Formula cells use stored values when available. Legacy encoding detection cannot prove the intended character set. Numeric statistics in Generic mode use Pandas numeric types and are exploratory. Use the Retail analytical pipeline for its established Decimal calculations.

## Process and reuse a Retail upload

In **Data Upload**, choose the layout, upload the source tables and review mapping suggestions, reader settings and KPI field coverage. Confirm replacement if a dataset is already active. **Process Data & Generate Dashboard** invokes the existing validated pipeline. The app activates the new dataset and opens **Executive Dashboard** after processing succeeds. A failed load or a result with zero accepted transaction lines leaves the previous dataset active. Partial acceptance retains quality and quarantine evidence for review in **Data Quality**.

Use **Download mapping profile** to save a versioned JSON file. It contains the layout, role-to-header mappings, worksheet names, reader settings and declared transaction currency. It excludes source records, file paths and source filenames. Header and worksheet names can still be sensitive. To reuse it, select the matching layout and choose **Reuse a mapping profile → Apply mapping profile**. Upload the new data and review the restored settings and missing headers before processing. Profiles are downloaded only on request and retained in the current browser session when imported.

## Executive Dashboard

The Retail destination groups Executive Overview, Sales Performance, Profitability, Products & Stores and Time Analysis in one dashboard. The Business view selector renders the selected section. All sections use the same active Retail filters and existing KPI calculations. Financial charts and highlights remain separated by transaction currency.

The overview summarizes eligible revenue and ranks available countries, categories and stores using the filtered metrics. Highlights report values and ties without inferring causes. Products & Stores ranks revenue and gross profit where item and store identifiers exist. Time Analysis groups dated lines into calendar months, quarters or years and reports excluded undated lines. Year-over-year growth and units sold stay unavailable pending approved rules for comparable periods and the treatment of returns and services.

## Local data handling and publication review

The tracked sample CSVs are synthetic. Streamlit binds to loopback, disables usage telemetry and keeps active results in session state. Upload processing materializes temporary files locally. The CLI writes artifacts to its chosen output directory. The repository ignores local environments, .env files, work folders and outputs. No application credentials are required.

Quality counts and reconciliation aggregates are designed for review. Even aggregate results can be sensitive for real business data. Row-level explorer, quarantine, issue and transformation downloads intentionally retain source values. Retail profile exports can include example values. The CLI manifest can contain configured paths, and terminal errors can include diagnostic file context. Dictionary and mapping exports exclude input rows but can disclose user-entered descriptions, file basenames, sheet names or headers. Review and redact artifacts before distributing them.

The public-release prep scan covered all locally available Git refs and checked filenames and recognizable credential signatures. No matching credential signatures or tracked environment or output artifacts were found by these checks. The history contains one distinct commit author address outside the GitHub noreply domain and a simulated Windows path in a test. Review author disclosure and rerun a comprehensive history and artifact scan before making the repository public. This local app has no production authentication or deployment hardening.
