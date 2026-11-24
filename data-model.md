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
