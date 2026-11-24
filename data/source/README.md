# European retail and services — synthetic IKEA-inspired case study

Independent fictional dataset. Not affiliated with IKEA; no real stores, prices, customers or transactions. Market coverage is illustrative, not an official store footprint. All monetary values are simulated EUR excluding VAT; market currency is descriptive only. No exchange rates, returns or tax modeled.

## Tables
- dim_store: store_id PK; fictional store, country, market_currency.
- dim_item: item_id PK; product/service type, category, name, reference price and cost in EUR.
- orders: order_id PK; order date, store_id FK, channel, customer segment.
- sales_lines_raw: line_id (expected unique), order_id FK, item_id FK, quantity, unit price and cost EUR, discount_rate (fraction).
- sales_lines_clean: reference baseline for testing only; do not use as analysis input.

## Quality challenge
Raw contains 100 duplicate rows, 100 missing prices, 100 invalid negative quantities (returns are not modeled), 100 unknown item IDs and 100 invalid discounts. Errors are on distinct original rows. Quarantine invalid rows and document any repairs; use reference baseline only for validation.

## KPIs
Revenue = quantity * unit_price_eur * (1-discount_rate); cost = quantity * unit_cost_eur; gross profit = revenue - cost; margin = gross profit / revenue; AOV = revenue / distinct order IDs with valid lines. Round reported monetary totals to cents.

Suggested analyses: product vs service revenue, margin by country, channel performance, monthly trends, service attachment rate (orders containing both types / orders containing products), quality exceptions.
