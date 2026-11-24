# KPI definitions

The default input is one accepted row per transaction line. Map semantic fields explicitly. Required fields depend on the metric. Optional dimensions remain unavailable when absent. Use finite values and a single currency per financial group. Apply dated, documented FX rates and a documented conversion policy before combining currencies. Round for presentation after aggregation.

| KPI | Formula | Required fields and edge cases |
| --- | --- | --- |
| Total revenue | Sum(quantity × unit price × (1 − discount fraction)) | quantity, unit price, discount, currency. Use verified net revenue if mapped instead. Apply a zero discount default only when confirmed. |
| Total cost | Sum(quantity × unit cost) | quantity, unit cost, currency. Use verified line cost if mapped instead. Incomplete cost coverage makes the full-scope total unavailable. |
| Gross profit | Revenue − cost | Both totals on identical lines and currency basis. |
| Gross profit margin | Gross profit ÷ revenue | Same scope as profit. Zero revenue makes margin unavailable. |
| Order count | Count distinct order keys with accepted in-scope lines | Globally unique or explicitly composite order key. Group counts need not sum to the overall count. |
| Average order value | Revenue ÷ distinct orders contributing to that revenue | Revenue and order key on identical scope. Zero orders makes AOV unavailable. |
| Revenue growth | (Current revenue − prior revenue) ÷ prior revenue | Date, revenue inputs, comparable periods, filters and currency basis. Missing, incomplete or nonpositive prior revenue makes percentage growth unavailable. |
| Product versus service revenue | Sum revenue by normalized item type | Revenue inputs and verified type. Label unmapped classifications explicitly. |
| Country and store performance | Group eligible KPIs by country or stable store key | Verified geographic and store mapping. Use group-level denominators and consistent currency scope. |
| Sales channel performance | Group eligible KPIs by normalized sales channel | Verified channel mapping. Report unknown classification separately. |
| Service attachment rate | Distinct orders with both product and service ÷ distinct orders with product | Order key and item type across qualifying basket lines. Service-only orders are outside the denominator. Zero product orders or materially incomplete type coverage makes the rate unavailable. |

Use a declared period grain and timezone where relevant. For attachment, preserve all qualifying basket lines when selecting orders by an order-level filter. A line-level filter changes the measured basket and must be disclosed. For signed returns, tax inclusivity and canceled orders, use explicit rules supplied by the user. Avoid substituting catalog reference prices for missing transactional values without an approved policy.
