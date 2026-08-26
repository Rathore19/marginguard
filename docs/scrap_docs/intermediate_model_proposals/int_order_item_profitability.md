# int_order_item_profitability

Status: existing intermediate model; reuse, do not duplicate.

## Summary

| Field | Value |
| --- | --- |
| Grain | One row per `order_item_id`. |
| Primary key | `order_item_id`. |
| Purpose | Provide product-line revenue, cost, discount, and gross-profit measures. |
| Inputs | `stg_order_items`, `stg_orders`, `stg_products`. |
| First consumers | Product discount mart, category margin mart, promoted order item context. |
| Justification | Product discount analysis needs item-line grain; promotion-level models are too aggregated for product decisions. |

## Columns And Metrics

| Column/metric | Business definition | Formula if applicable | Origin |
| --- | --- | --- | --- |
| `order_item_id` | Unique order item line. | Not applicable. | Taken from `stg_order_items`. |
| `order_id` | Order containing the item. | Not applicable. | Taken from `stg_order_items`. |
| `customer_id` | Customer who placed the order. | Not applicable. | Taken from `stg_orders`. |
| `product_id` | Product sold on the line. | Not applicable. | Taken from `stg_order_items`. |
| `order_timestamp` | Order timestamp. | Not applicable. | Taken from `stg_orders`. |
| `country_code` | Order market. | Not applicable. | Taken from `stg_orders`. |
| `order_status` | Order status. | Not applicable. | Taken from `stg_orders`. |
| `order_promotion_id` | Promotion used on the order, if any. | Not applicable. | Taken from `stg_orders.promotion_id`. |
| `category` | Product category. | Not applicable. | Taken from `stg_products`. |
| `brand_type` | Product brand type. | Not applicable. | Taken from `stg_products`. |
| `quantity` | Units bought on line. | Not applicable. | Taken from `stg_order_items`. |
| `unit_list_price` | Unit list price. | Not applicable. | Taken from `stg_order_items`. |
| `unit_selling_price` | Unit selling price after item discount. | Not applicable. | Taken from `stg_order_items`. |
| `unit_cost` | Unit product cost. | Not applicable. | Taken from `stg_order_items`. |
| `line_list_revenue` | Product line value before item discount. | `quantity * unit_list_price`. | Generated in model; canonical metric exists. |
| `line_product_revenue` | Product line revenue after item discount. | `quantity * unit_selling_price`. | Generated in model; canonical metric exists. |
| `line_product_cost` | Product line cost. | `quantity * unit_cost`. | Generated in model; canonical metric exists. |
| `line_product_discount` | Item-level product discount. | `quantity * (unit_list_price - unit_selling_price)`. | Generated in model; canonical metric exists. |
| `line_gross_profit` | Product-line profit before delivery, refunds, and order discount allocation. | `line_product_revenue - line_product_cost`. | Generated in model; canonical metric exists. |
| `line_gross_margin_percentage` | Share of product revenue remaining after product cost. | `line_gross_profit / line_product_revenue`; null when revenue is zero. | Generated in model; canonical metric exists. |
| `order_* context fields` | Order header context retained for reconciliation. | Not allocated to line rows. | Taken from `stg_orders`. |

## Recommendation

Keep this model. Use it as the base for product-line promotion analysis instead
of rebuilding product economics in product marts.
