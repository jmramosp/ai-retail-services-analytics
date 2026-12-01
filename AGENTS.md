# Repository instructions

- Write code and documentation in English. Explain decisions to the project owner in Spanish.
- Treat project datasets as synthetic and the project as independent of and unaffiliated with IKEA.
- Preserve original datasets byte for byte. Read from `data/raw/` and write derived data to a separate directory.
- Base schema and relationship claims on evidence. Mark inferred types, keys and relationships as candidates until validated.
- Record technical decisions and their rationale in DEVELOPMENT-LOG.md. Record notable changes in CHANGELOG.md.
- Use local tools. Paid APIs and cloud services are outside scope.
- Keep the completed V1.0 scope stable: deterministic Python ingestion, validation, reconciliation and KPIs, the Streamlit Retail dashboard and secondary Generic Analytics. The six Skills are data-quality, data-cleaning, retail-analytics, executive-report, github-documentation and data-dictionary. Skills guide development and Python functions execute at runtime.
- Obtain explicit approval before any GitHub push.
- Report computed results only when backed by reproducible analysis of the supplied data.

- Keep project Skills in `.agents/skills/`. Use the shared contracts in `docs/skill-workflow.md` for interoperable workflows.
- Use declared currency and FX policies. Report unsupported metrics as unavailable with the reason.

## Phase Git workflow

- Keep main stable. Use a dedicated branch and pull request targeting main for each development phase.
- Obtain separate approval to synchronize main, create or switch branches, commit, push, open a pull request and merge.
- Run tests and review the diff before requesting commit approval. Include scope, changed files, decisions, business rules, actual test results, risks, limitations and reproduction instructions in the pull request.
- Synchronize local main after an approved merge. Avoid force push, hard reset and unrelated-history merges. Obtain explicit approval for file deletion, branch deletion and destructive operations.

- Keep uploaded data local to isolated sessions. Do not commit credentials, private data or generated artifacts. Require explicit approval for public visibility, licensing, history changes and hosted deployment.
