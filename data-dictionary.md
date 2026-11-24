# Data dictionary

All five source CSVs use UTF-8, comma delimiters and headers. The files are synthetic and unaffiliated with IKEA. Monetary values are simulated EUR excluding VAT. Market currency describes the store market. No FX, returns or tax are modeled. Types below describe recommended Pandas loading. Validate finiteness and apply an explicit rounding policy for monetary calculations.

| CSV in `data/raw/` | Rows | Grain | Primary key | Foreign keys |
| --- | ---: | --- | --- | --- |
| dim_store.csv | 60 | One fictional store | store_id | |
| dim_item.csv | 151 | One product or service catalog item | item_id | |
| orders.csv | 20,000 | One order header | order_id | store_id → dim_store |
| sales_lines_raw.csv | 50,229 | One recorded order-line observation, including repeats | line_id is the intended logical key, 50,129 distinct IDs | order_id → orders, item_id → dim_item |
| sales_lines_clean.csv | 50,129 | One order line in the reference baseline | line_id | order_id → orders, item_id → dim_item |

Verified primary keys are unique and complete across each respective file. All columns are populated except the 100 blank raw unit prices.

| Table | Column | Pandas type | Definition and observed domain |
| --- | --- | --- | --- |
| dim_store | store_id | string | Fictional store identifier with S prefix |
| dim_store | country | string | Market name across 30 illustrative markets |
| dim_store | store_name | string | Fictional store label |
| dim_store | market_currency | string | Three-letter descriptive currency code |
| dim_item | item_id | string | Catalog identifier with I prefix |
| dim_item | item_type | string | Product or Service |
| dim_item | category | string | Product category or service label, 14 distinct values |
| dim_item | item_name | string | Fictional catalog display name |
| dim_item | list_price_eur | Float64 | Catalog reference price per unit in EUR |
| dim_item | unit_cost_eur | Float64 | Catalog reference cost per unit in EUR |
| orders | order_id | string | Order identifier with O prefix |
| orders | order_date | datetime64[ns] | Calendar date formatted YYYY-MM-DD, 2023-01-01 through 2025-12-31 |
| orders | store_id | string | Store associated with the order |
| orders | channel | string | Online or Store |
| orders | customer_segment | string | Business or Consumer |
| Both sales line files | line_id | string | Logical line identifier with L prefix |
| Both sales line files | order_id | string | Parent order identifier |
| Both sales line files | item_id | string | Catalog item identifier, including invalid UNKNOWN in raw |
| Both sales line files | quantity | Int64 | Units per line, 1–4 in the baseline, including invalid -1 in raw |
| Both sales line files | unit_price_eur | Float64 | Pre-discount line price per unit in EUR, nullable in raw |
| Both sales line files | unit_cost_eur | Float64 | Line cost per unit in EUR |
| Both sales line files | discount_rate | Float64 | Fraction of unit price discounted, observed valid values 0, 0.05, 0.10 and 0.20, plus invalid 1.50 in raw |

## Quality checks

The raw file has 100 exact repeat rows beyond the first occurrence, across 100 repeated IDs. The repeated rows agree on every field. Four mutually exclusive defects each affect 100 raw rows: blank price, negative quantity, unknown item ID and discount above 1. Raw and baseline have identical distinct line ID sets. The baseline is a supplied validation fixture. V1.0 will build its analytical input from raw and document exclusions.

## Source checksums

| File | SHA-256 |
| --- | --- |
| dim_item.csv | e3a6bc08664267a2822f608ac12f328125c4117c6181509d213daeefec0d4717 |
| dim_store.csv | b0a0df3ca905a598902b9d26f9b07ac9d1650cf5022c6ed03de9df4a31710d67 |
| orders.csv | fca99ef9ec998ee2817d3d2c46de037899f6d8abbc8a4c7ab65109482abbf875 |
| sales_lines_clean.csv | 7284f4b59e47a281c0c77fcd012cade36ed66e6caab829707a9518962b7d8dbb |
| sales_lines_raw.csv | d7dff8963f3fbe5aabfb5ba12063722745273cab2df7660e0616d308d0810a65 |
