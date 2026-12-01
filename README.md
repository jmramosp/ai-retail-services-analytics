# AI Retail & Services Analytics

A portfolio project for IKEA-inspired retail and service operations across Europe. The supplied datasets are synthetic. This project is independent of and unaffiliated with IKEA.

**Version 1.0.0 release candidate.** Retail teams can turn compatible sales files into validated executive views while tracking rejected records and field lineage. The local app processes data deterministically in Python. Generative AI is reserved for a future assistant milestone.

## Dashboard preview

![Executive Dashboard with the synthetic Retail sample](docs/design/executive-desktop.png)

## Architecture

```mermaid
flowchart LR
    A["CSV, XLSX or synthetic sample"] --> B["Reader and schema mapping"]
    B --> C["Profile, validate and clean"]
    C --> D["Transform and reconcile"]
    D --> E["Currency-scoped KPIs"]
    D --> F["Quality, dictionary and lineage"]
    E --> G["Streamlit executive dashboard"]
    F --> G
    H["Generic uploads"] --> I["Independent advanced workspace"]
```

Python 3.12 and Pandas execute the pipeline. openpyxl reads workbooks, Streamlit provides the interface, Plotly renders charts, and pytest checks the analytical and interface workflows. The six Skills are development guidance. At runtime the app calls Python functions such as load_table, validate_tables, clean_tables, calculate_kpis and generate_dictionary.

## Repository layout

| Path | Purpose |
| --- | --- |
| `data/raw/` | Project source CSVs, preserved byte for byte |
| `data/source/` | Original dataset README and generator retained for provenance |
| `docs/` | Dataset inventory, data model and V1.0 implementation plan |
| `src/` | Python processing and analytics modules |
| `tests/` | Automated component and pipeline tests |
| `.agents/skills/` | Reusable Codex Skills and supporting references |

## Invoke a Skill

Open the repository in Codex. Mention the Skill by name and provide the input, output directory and relevant configuration. The [Codex skill discovery guide](https://developers.openai.com/blog/skills-agents-sdk) describes repository-local Skills.

| Skill | Example request |
| --- | --- |
| [Data dictionary](.agents/skills/data-dictionary/SKILL.md) | `$data-dictionary Generate a dictionary for the Orders worksheet and export JSON for review.` |
| [Data quality](.agents/skills/data-quality/SKILL.md) | `$data-quality Profile sales.xlsx, sheet Sales. Check Order ID completeness and write to outputs/quality.` |
| [Data cleaning](.agents/skills/data-cleaning/SKILL.md) | `$data-cleaning Map Order ID to order_id in sales.xlsx and log invalid records in outputs/clean.` |
| [Retail analytics](.agents/skills/retail-analytics/SKILL.md) | `$retail-analytics Calculate monthly revenue from validated lines by currency and save to outputs/kpis.` |
| [Executive report](.agents/skills/executive-report/SKILL.md) | `$executive-report Summarize verified KPI and quality evidence in outputs/brief.` |
| [GitHub documentation](.agents/skills/github-documentation/SKILL.md) | `$github-documentation Draft a README from verified repository evidence in outputs/readme-review.` |

## Documentation

- [Interactive dashboard](docs/dashboard.md)
- [UI specification](docs/UI-SPECIFICATION.md)
- [Design system](docs/DESIGN-SYSTEM.md)
- [Acceptance criteria](docs/ACCEPTANCE-CRITERIA.md)
- [Deployment checklist](docs/DEPLOYMENT.md)
- [Security and licensing review](docs/SECURITY-REVIEW.md)
- [Proposed v1.0.0 release notes](docs/RELEASE-v1.0.0.md)
- [Release verification](docs/RELEASE-VERIFICATION.md)
- [Data Dictionary and column lineage](docs/metadata.md)
- [Data dictionary](docs/data-dictionary.md)
- [Data model](docs/data-model.md)
- [Skill workflow and integration contracts](docs/skill-workflow.md)
- [V1.0 implementation plan](docs/v1-implementation-plan.md)
- [Development log](DEVELOPMENT-LOG.md)
- [Changelog](CHANGELOG.md)

## Python ingestion, profiling and validation

Checkpoint 3.2 adds a local CSV and XLSX reader and a descriptive profiling command. Checkpoint 3.3 adds configurable quality checks and a row-level issue ledger. See [Python pipeline](docs/python-pipeline.md) for setup, execution and test instructions.

## Run the full local pipeline

```powershell
.\.venv\Scripts\python.exe -m src.pipeline --config config/retail_synthetic.json --output-dir outputs/pipeline-review
```

The run produces quality reports, accepted and quarantined records, an analytical fact, KPIs and reconciliation evidence. See [Python pipeline](docs/python-pipeline.md) for installation, tests and limitations.

## Launch the dashboard

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dashboard.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Select **Use sample data** on Home or map CSV and XLSX uploads under **Data Upload**. Choose **Process Data & Generate Dashboard** to validate and open the executive view. Review any exclusions and reconciliation in **Data Management**.

Use **Home**, **Data Upload** and **Executive Dashboard** for the Retail workflow. The sidebar groups Retail quality and metadata under **Data Management**, with Generic Analytics under **Advanced Analytics**.
