# int_promotion_order_context

Status: existing intermediate model; reuse, do not duplicate.

## Summary

| Field | Value |
| --- | --- |
| Grain | One row per promoted `order_id`. |
| Primary key | `order_id`. |
| Purpose | Attach promotion configuration to orders that used a promotion. |
| Inputs | `int_order_financials`, `stg_promotions`. |
| First consumers | `fct_promoted_order_performance`, `fct_promotion_performance`, customer promotion behavior marts. |
| Justification | Gives marts a clean promoted-order dataset without repeatedly joining order financials to promotion config. |

## Columns And Metrics

| Column/metric | Business definition | Formula if applicable | Origin |
| --- | --- | --- | --- |
| `order_id` | Unique promoted order. | Not applicable. | Taken from `int_order_financials`. |
| `customer_id` | Customer who placed the promoted order. | Not applicable. | Taken from `int_order_financials`. |
| `promotion_id` | Promotion used on the order. | Not applicable. | Renamed from `int_order_financials.order_promotion_id`. |
| `promotion_name` | Human-readable campaign name. | Not applicable. | Taken from `stg_promotions`. |
| `promotion_type` | Promotion mechanism. | Accepted values: percentage, fixed, free delivery, product discount. | Taken from `stg_promotions`. |
| `discount_value` | Configured promotion discount value. | Interpretation depends on `promotion_type`. | Taken from `stg_promotions`. |
| `promotion_start_date` | Promotion active start date. | Not applicable. | Taken from `stg_promotions.start_date`. |
| `promotion_end_date` | Promotion active end date. | Not applicable. | Taken from `stg_promotions.end_date`. |
| `promotion_duration_days` | Inclusive active campaign length. | `date_diff(day, start_date, end_date) + 1`. | Generated in model. |
| `target_segment` | Intended campaign segment. | Not applicable. | Taken from `stg_promotions`. |
| `minimum_order_value` | Minimum subtotal for qualification. | Not applicable. | Taken from `stg_promotions`. |
| `new_customers_only` | Whether campaign is restricted to new customers. | Not applicable. | Taken from `stg_promotions`. |
| `order_in_promotion_window` | Whether the order date falls inside the campaign window. | `order date between start_date and end_date`. | Generated in model. |
| `order_meets_minimum_value` | Whether order subtotal meets the configured threshold. | `order_subtotal_amount >= minimum_order_value`. | Generated in model. |
| `is_percentage_discount` | Flag for percentage-discount campaigns. | `promotion_type = 'percentage_discount'`. | Generated in model. |
| `is_fixed_discount` | Flag for fixed-discount campaigns. | `promotion_type = 'fixed_discount'`. | Generated in model. |
| `is_free_delivery` | Flag for free-delivery campaigns. | `promotion_type = 'free_delivery'`. | Generated in model. |
| `is_product_discount` | Flag for product-discount campaigns. | `promotion_type = 'product_discount'`. | Generated in model. |
| `order_* financial fields` | Order economics for the promoted order. | Same formulas as `int_order_financials`. | Taken from `int_order_financials`. |

## Recommendation

Keep this model as the promoted-order fact foundation. Marts should not recreate
the order-to-promotion join.
