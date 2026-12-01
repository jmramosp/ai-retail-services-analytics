# Retail & Services Analytics

## Project Overview
An **Automated Retail Business Intelligence & Reporting Platform** for turning compatible CSV and Excel files into a validated executive dashboard.

This is an independent portfolio project. All datasets are synthetic and do not represent actual IKEA business data. This project is not affiliated with, endorsed by, or sponsored by IKEA.

## Business Need
Retail teams need repeatable financial reporting with enough evidence to explain which records were accepted, rejected or excluded.

## Business Problem
Inconsistent headers, missing prices, duplicate transactions and broken references can distort dashboard totals. Uploads also vary in encoding, delimiter and worksheet structure.

## Implemented Solution
The application maps compatible files into a Retail data contract, validates and reconciles the results, and opens an executive dashboard. Generic Analytics remains available under Advanced Settings.

## Executive Dashboard Preview
![Executive Dashboard with synthetic Retail data](docs/design/executive-desktop.png)

## Business Workflow
**Data Upload → Process Data & Generate Dashboard → Executive Dashboard.** Review mapping suggestions and confirm the source settings before processing. A failed replacement leaves the active dataset available.

## Technical Architecture
```mermaid
flowchart LR
  A[CSV or XLSX] --> B[Reader and schema mapping]
  B --> C[Validate, clean and reconcile]
  C --> D[Currency-scoped KPIs]
  C --> E[Quality, dictionary and lineage]
  D --> F[Streamlit executive dashboard]
  E --> F
```
Python 3.12, Pandas and openpyxl process data locally. Streamlit and Plotly render the interface.

## Data Engineering Pipeline
The pipeline profiles inputs, validates keys and values, separates duplicates and rejected records, checks join cardinality and produces reconciled facts. [Pipeline guide](docs/python-pipeline.md)

## Data Model and KPIs
Retail supports one transaction table or related sales lines, orders, items and stores. Financial outputs remain separated by transaction currency. [Model and field coverage](docs/data-model.md)

## Data Quality and Governance
Review exceptions and reconciliations in Advanced Settings. The dictionary distinguishes observed, inferred and confirmed metadata. [Metadata and lineage](docs/metadata.md) · [Security review](docs/SECURITY-REVIEW.md)

## Skill Engineering
Six Skills guide development and evidence review. Streamlit invokes deterministic Python functions such as load_table, validate_tables, clean_tables and calculate_kpis. AI assisted development. v1.0.0 has no runtime LLM or conversational assistant. [Skill workflow](docs/skill-workflow.md)

## Verified Results
The synthetic run reconciled **70,440 operational input records** to **69,940 accepted records**, with **49,729 accepted sales lines**, **100 duplicate sales lines** and **400 quarantined sales lines**. Retail KPIs matched the reference and the five original hashes were unchanged. **53 automated tests passed locally**. [Release verification](docs/RELEASE-VERIFICATION.md)

## Automated Testing and CI
pytest covers ingestion, validation, reconciliation, metadata and Streamlit workflows. The [CI workflow](.github/workflows/ci.yml) runs these checks and a local Streamlit smoke test on Ubuntu with Python 3.12. See the PR for actual CI status.

## Installation
From the repository root with Python 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open Home and choose **Use sample data**, or upload supported data. [User guide](docs/dashboard.md)

## Deployment
The [v1.0.0 release](https://github.com/jmramosp/ai-retail-services-analytics/releases/tag/v1.0.0) is public on GitHub. Try the [hosted Streamlit demo](https://retail-services-analytics.streamlit.app/) with synthetic or anonymized test data. [Deployment guide](docs/DEPLOYMENT.md)

## Known Limitations
Rectangular input tables are required. Excel formulas use cached values. Growth and units sold require approved business policies. The local demo lacks production authentication. Only upload synthetic or anonymized test data to a public demo.

## Future Roadmap
A future assistant could interpret questions against the validated metadata and analytical functions. [V1 plan](docs/v1-implementation-plan.md) · [Release notes](docs/RELEASE-v1.0.0.md)

## License

[MIT](LICENSE) applies to the project code and documentation authored by Jose Ramos. The supplied synthetic datasets and generator in `data/`, dashboard screenshot images in `docs/design/`, and third-party material are outside this grant. Dependencies retain their respective licenses. See the [redistribution review](docs/SECURITY-REVIEW.md#redistribution-review) for the separate owner authorization covering the bundled assets.

## Author
**JRAMOSP** — BI & Data Engineering | Microsoft Certified. [GitHub](https://github.com/jmramosp) · [Website](https://www.jmramosp.com)
