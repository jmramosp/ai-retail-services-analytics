# Python pipeline

## Ingestion and profiling

Create a local Python 3.12 virtual environment and install the pinned runtime and test requirements.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m src.profiling.data_profiler --config config/retail_synthetic.json --output-dir outputs/profile-run
```

Choose a fresh output directory for each run. Paths in the configuration are relative to the configuration file. A table provides its logical name, path and grain. It may declare source header aliases, types and primary-key fields. CSV supports a declared encoding and delimiter. XLSX requires an explicit worksheet.

`load_sources` reads the catalog. `load_table` returns the raw Pandas frame, original headers and the SHA-256 of the bytes parsed. The frame index is the one-based data-record ordinal, interpreted with the table name and optional sheet. CSV whitespace and missing-value tokens are preserved as read. XLSX retains underlying stored cell values, including text identifiers. Display formats are not reconstructed and formulas use cached values, which may be missing.

`profile_table` returns descriptive counts, candidate types, representative values, finite numeric distributions, exact repeats beyond the first occurrence and counts for declared keys when available. Numeric statistics cover parseable finite values. Blank and whitespace-only cells count as missing. A candidate type or distribution is descriptive evidence. Business validation and quality scoring are planned for the next checkpoint.

The CLI processes the four operational tables and writes `profiling-report.json` only after all inputs have been read and profiled. The supplied clean reference is excluded from operational input. Inputs are read in memory. Very large files may require a future chunked implementation.

The data-quality Skill guides what the profile records. The github-documentation Skill guides the verified usage instructions. Python invokes application functions directly.

## Checkpoint verification

Nine pytest cases passed. The synthetic run profiled 70,440 records across four tables. Sales lines had 100 exact repeats beyond the first occurrence, 200 rows in repeated line ID groups and 100 missing prices. All five source hashes matched before and after the run.

## Data quality validation

```powershell
.\.venv\Scripts\python.exe -m src.validation.data_validator --config config/retail_synthetic.json --output-dir outputs/quality-review
```

The catalog maps each table to required fields, domain rules and foreign keys under `quality`. Declared table types govern conversion checks. Domains may define minimums, maximums, allowed values and a date format. Foreign keys support multiple columns and explicit nullability. A parent key must be complete and unique before child references are evaluated. For a nullable composite reference, any missing component skips the matching check.

`validate_tables` returns check outcomes and an issue ledger without modifying input frames. The CLI writes `quality-checks.csv`, `quality-issues.csv` and `quality-summary.json` to a fresh directory. The ledger records a table, sheet, source ordinal, record key, original values, severity and recommended action. A blocked check has a reason and no row-level denominator.

The score counts each eligible scored row-check pair. Required-value checks include blanks. Type checks use present values. Domain checks use values that passed conversion. The exact-repeat check scores only copies beyond the first as failures. Repeated key group membership is informational and conflicting key groups are errors. Missing evidence for a required scored check makes the overall score unavailable. Customers can configure signed amounts and returns by specifying their own domains. Statistical outliers are not inherently rule violations.

On the synthetic inputs, the validator observed 400 errors, 100 exact-repeat warnings and 200 informational key-group entries, across 600 affected rows. The score was 99.9687 percent, with 1,598,403 passing scored evaluations out of 1,598,903 and zero blocked checks. Four error categories matched Phase 1: missing prices, invalid quantities, invalid discounts and unknown item IDs. These counts are validation evidence. Record disposition belongs to the cleaning checkpoint.

## Full pipeline

```powershell
.\.venv\Scripts\python.exe -m src.pipeline --config config/retail_synthetic.json --output-dir outputs/pipeline-review
.\.venv\Scripts\python.exe -m pytest -q
```

Use a fresh output directory. The pipeline publishes completed artifacts as one directory. A blocked run exits with a diagnostic and leaves no completed output directory. CSV inputs and explicitly selected XLSX sheets share the same downstream contract.

| Stage | Entry point | Output |
| --- | --- | --- |
| Ingestion and profiling | `load_table`, `profile_table` | Raw frames with source ordinals and `profiling-report.json` |
| Validation | `validate_tables` | Quality summary, evaluated rules and row-level issues |
| Cleaning | `clean_tables` | `accepted/`, `duplicates/`, `quarantine/` and `transformations.csv` |
| Transformation | `transform_fact` | `analytical-fact.csv` with validated dimension joins, month and year, and line financial values |
| Analytics | `calculate_kpis` | `kpis.csv` with evidence identifiers, grouping, scope, currency, record counts, method and availability |
| Orchestration | `run_pipeline` | `reconciliation.json`, `manifest.json`, `pipeline.log` and the artifacts above |

Configuration uses canonical field names for the declared schema and rules. Map source aliases in the table catalog before validation. Cleaning uses lowercase snake case for remaining headers, trims text and applies optional per-field `text_aliases`. It retains the first exact occurrence and quarantines conflicting primary-key groups and rows with unresolved references. Parent exclusions propagate until the accepted tables are stable. Exclusions and field changes retain original row locators. Unresolved schema or relationship configuration blocks publication. Blank optional typed values stay missing.

The fact joins declare keys and projected fields, require many-to-one cardinality and preserve the original line count. Monetary calculations use Decimal and retain precision until presentation. The synthetic case declares EUR as transaction currency. Other datasets can map a currency column. KPI results are grouped by currency and never converted. No currency is inferred from a market label.

Revenue sums quantity × unit price × (1 − discount). Cost sums quantity × unit cost. Gross profit subtracts cost from revenue, gross margin divides profit by revenue, and average order value divides revenue by the distinct in-scope order count. Service attachment divides orders with both product and service by orders with product. Missing inputs, incomplete classifications or zero denominators can make a metric unavailable. Attachment is unavailable for line-level filters or categories that can split a basket. The demo emits overall KPIs and separate groupings by country, store, category, month, item type and sales channel. Revenue growth is deferred until a comparable-period coverage policy is defined.

Financial reconciliation separates calculable raw values, duplicate contributions, quarantine contributions and processed totals by currency. The raw diagnostic includes computable signed quantities. Missing financial inputs and invalid discounts are tracked as unavailable for the affected measure. The supplied clean reference validates accepted line keys and the four monetary input fields. It never supplies replacement records or prices.

The project Skills guide design and evidence review. The Python runtime calls Python functions. The data-quality and data-cleaning Skills inform validation and cleaning. Retail-analytics informs joins, KPI definitions and currency policy. Executive-report and github-documentation inform evidence presentation and repository documentation.

## Flexible source options

The catalog can set `encoding`, `delimiter`, `header_row`, `decimal_separator` and `thousands_separator` per table. Existing configurations retain their UTF-8-with-optional-BOM, comma and first-row defaults. A CSV delimiter may be selected manually or resolved from comma, semicolon, tab and pipe. A rectangular single-column file produces an explicit notice. Ambiguous or ragged multi-column layouts require an explicit choice. Auto decoding checks for a UTF-8 BOM, then tries strict UTF-8 and Windows-1252 before falling back to Latin-1 with a notice. Windows-1252 and Latin-1 cannot always be distinguished from bytes alone. The profile records resolved settings and notices.

CSV header rows are one-based logical records, while XLSX header rows are one-based worksheet rows. Each worksheet is a separate table with an explicit sheet name. Merged headers, irregular report blocks and formulas without cached values require source preparation. Openpyxl reads stored values without executing formulas.

Localized numbers are interpreted only for profiling or downstream numeric fields. The raw cells, source headers, source ordinals and file bytes are preserved. Mixed parseability is reported in the profile. Leading-zero integer-like values are kept as text candidates unless a business schema explicitly requires numeric interpretation. Numeric parsing validates grouping before removing thousands separators. Both Streamlit upload modes expose these reader settings.
