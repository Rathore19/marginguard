# int_promoted_order_item_context

Status: proposed candidate intermediate model; add only if product/category promotion marts are next.

## Summary

| Field | Value |
| --- | --- |
| Grain | One row per promoted `order_item_id`. |
| Primary key | `order_item_id`. |
| Purpose | Attach promotion configuration to promoted order-item lines for product discount and category campaign analysis. |
| Inputs | `int_order_item_profitability`, `stg_promotions` or `int_promotion_order_context`. |
| First consumers | `fct_product_discount_performance`, category discount performance mart, product promotion diagnostics. |
| Justification | Existing product-line model has `order_promotion_id` but not full campaign configuration. This model avoids repeated item-to-promotion joins in product marts. |

## Proposed Columns And Metrics

| Column/metric | Business definition | Formula if applicable | Origin |
| --- | --- | --- | --- |
| `order_item_id` | Unique promoted order item line. | Not applicable. | Taken from `int_order_item_profitability`. |
| `order_id` | Order containing the item. | Not applicable. | Taken from `int_order_item_profitability`. |
| `customer_id` | Customer who placed the order. | Not applicable. | Taken from `int_order_item_profitability`. |
| `product_id` | Product sold on line. | Not applicable. | Taken from `int_order_item_profitability`. |
| `promotion_id` | Promotion used on the order. | `order_promotion_id`. | Renamed from `int_order_item_profitability`. |
| `promotion_name` | Campaign name. | Not applicable. | Taken from `stg_promotions` or `int_promotion_order_context`. |
| `promotion_type` | Campaign mechanism. | Not applicable. | Taken from upstream promotion context. |
| `target_segment` | Intended campaign segment. | Not applicable. | Taken from upstream promotion context. |
| `category` | Product category. | Not applicable. | Taken from `int_order_item_profitability`. |
| `brand_type` | Product brand type. | Not applicable. | Taken from `int_order_item_profitability`. |
| `quantity` | Units sold on line. | Not applicable. | Taken from `int_order_item_profitability`. |
| `line_* profitability fields` | Product-line economics. | Same as `int_order_item_profitability`. | Taken from `int_order_item_profitability`. |
| `has_item_level_discount` | Whether the item line has item-level discounting. | `unit_selling_price < unit_list_price`. | Proposed generated field. Metric approval needed before canonical use. |
| `line_discount_rate` | Item-level discount share of line list revenue. | `line_product_discount / line_list_revenue`; null when list revenue is zero. | Proposed generated field. Metric approval needed before canonical use. |
| `order_discount_amount` | Order-level discount context. | Not allocated to item rows. | Taken from `int_order_item_profitability`. |

## Recommendation

Add this only when the next mart is product/category discount performance. It is
not needed for a pure promotion campaign mart because `int_promotion_performance`
already covers promotion-level summaries.
