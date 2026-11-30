# Data model

The diagram shows the intended relationships. Each child has one parent per key. A parent can have zero or more children under the model. The table below reports what was observed in this snapshot.

```mermaid
erDiagram
    DIM_STORE ||--o{ ORDERS : serves
    ORDERS ||--o{ SALES_LINES_RAW : contains
    DIM_ITEM ||--o{ SALES_LINES_RAW : describes
    ORDERS ||--o{ SALES_LINES_CLEAN : contains
    DIM_ITEM ||--o{ SALES_LINES_CLEAN : describes
    DIM_STORE {
        string store_id PK
    }
    ORDERS {
        string order_id PK
        string store_id FK
    }
    DIM_ITEM {
        string item_id PK
    }
    SALES_LINES_RAW {
        string line_id "Logical key with repeated values"
        string order_id FK
        string item_id FK "100 unresolved references"
    }
    SALES_LINES_CLEAN {
        string line_id PK
        string order_id FK
        string item_id FK
    }
```

| Child key | Parent | Matched children per parent | Parent keys without children | Orphan child rows |
| --- | --- | ---: | ---: | ---: |
| orders.store_id | dim_store.store_id | 287–379 | 0 | 0 |
| sales_lines_raw.order_id | orders.order_id | 1–5 | 0 | 0 |
| sales_lines_raw.item_id | dim_item.item_id | 265–1,046 | 0 | 100 |
| sales_lines_clean.order_id | orders.order_id | 1–4 | 0 | 0 |
| sales_lines_clean.item_id | dim_item.item_id | 266–1,046 | 0 | 0 |

Join lines to orders by order_id and to the catalog by item_id. Join order headers to stores by store_id. Validate each join as many-to-one and retain unmatched rows during validation so that the 100 raw item orphans are visible. Check row counts after each join. The clean file represents the same logical line population as raw and is a reference fixture for validation.

## Retail upload contract

Choose the layout that matches the source grain. Both layouts use the original CSV or XLSX reader and retain source column names in the dictionary and lineage.

| Layout or table role | Grain and keys | Required source fields after mapping |
| --- | --- | --- |
| Single transaction table | One transaction line. Primary key: line_id. order_id identifies the basket. | line_id, order_id |
| Stores | One store. Primary key: store_id. | store_id, country, store_name, market_currency |
| Items | One catalog item. Primary key: item_id. | item_id, item_type, category, item_name, list_price_eur, unit_cost_eur |
| Orders | One order. Primary key: order_id. Foreign key: store_id. | order_id, order_date, store_id, channel, customer_segment |
| Sales lines | One line. Logical primary key: line_id. Foreign keys: order_id and item_id. | line_id, order_id, item_id, quantity, unit_price_eur, unit_cost_eur, discount_rate |

The related layout requires all four tables and a declared transaction currency. market_currency describes the store market. It does not set the transaction currency. The single-table layout can map a currency column or declare one currency. Amounts from different currencies remain separate.

The single-table layout also accepts quantity, unit_price, unit_cost, discount, currency, order_date, item_type, item_id, category, country, store_id and channel. IDs and labels are strings, quantity is integral, prices and discount are decimal, and order_date is a date. Discount is a fraction between zero and one under the current Retail contract. Retail item types distinguish Product and Service. The related layout uses unit_price_eur, unit_cost_eur and discount_rate as existing input names. The reconciled fact exposes the semantic fields used by the analytical layer.

| KPI | Minimum input coverage |
| --- | --- |
| Revenue | Quantity, unit price, discount fraction and transaction currency |
| Total cost | Quantity, unit cost and transaction currency |
| Gross profit and margin | Revenue and cost inputs at the same grain and currency. Margin also needs nonzero revenue. |
| Orders | Valid order identifiers |
| Average order value | Revenue inputs and valid order identifiers within the same eligible scope |
| Service attachment rate | Valid order identifiers and complete item classification for qualifying baskets |

Mapping uses exact canonical names first. Scoped aliases can suggest alternatives such as SKU for item_id, Fecha Venta for order_date and Precio Unitario for unit_price. Competing aliases require a manual choice. Aggregate totals such as Total Sales or Importe Venta do not imply a unit price. Review the proposed mappings and the detected source types. The upload page distinguishes required fields from inputs needed for specific KPIs. Field presence alone does not guarantee valid values, complete relationships or KPI availability. A column with its original canonical name passes through without an explicit alias.
