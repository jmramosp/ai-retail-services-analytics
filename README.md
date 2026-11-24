# AI Retail & Services Analytics

A portfolio project for IKEA-inspired retail and service operations across Europe. The supplied datasets are synthetic. This project is independent of and unaffiliated with IKEA.

Phase 1 profiles the five supplied CSVs and documents their schema and relationships. Phase 2 provides reusable Codex Skills. The local Python pipeline and dashboard are planned for V1.0.

## Repository layout

| Path | Purpose |
| --- | --- |
| `data/raw/` | Project source CSVs, preserved byte for byte |
| `data/source/` | Original dataset README and generator retained for provenance |
| `docs/` | Dataset inventory, data model and V1.0 implementation plan |
| `src/` | Reserved for Python code after approval |
| `tests/` | Reserved for validation and regression tests |
| `.agents/skills/` | Reusable Codex Skills and supporting references |

## Invoke a Skill

Open the repository in Codex. Mention the Skill by name and provide the input, output directory and relevant configuration. The [Codex skill discovery guide](https://developers.openai.com/blog/skills-agents-sdk) describes repository-local Skills.

| Skill | Example request |
| --- | --- |
| [Data quality](.agents/skills/data-quality/SKILL.md) | `$data-quality Profile sales.xlsx, sheet Sales. Check Order ID completeness and write to outputs/quality.` |
| [Data cleaning](.agents/skills/data-cleaning/SKILL.md) | `$data-cleaning Map Order ID to order_id in sales.xlsx and log invalid records in outputs/clean.` |
| [Retail analytics](.agents/skills/retail-analytics/SKILL.md) | `$retail-analytics Calculate monthly revenue from validated lines by currency and save to outputs/kpis.` |
| [Executive report](.agents/skills/executive-report/SKILL.md) | `$executive-report Summarize verified KPI and quality evidence in outputs/brief.` |
| [GitHub documentation](.agents/skills/github-documentation/SKILL.md) | `$github-documentation Draft a README from verified repository evidence in outputs/readme-review.` |

## Documentation

- [Data dictionary](docs/data-dictionary.md)
- [Data model](docs/data-model.md)
- [Skill workflow and integration contracts](docs/skill-workflow.md)
- [V1.0 implementation plan](docs/v1-implementation-plan.md)
- [Development log](DEVELOPMENT-LOG.md)
- [Changelog](CHANGELOG.md)
