# int_promotion_order_context

Grain: one row per promoted `order_id`.

Primary key: `order_id`.

Purpose: attach promotion configuration to orders that used a promotion.

## Record Definition

A record exists when an order has a non-null `promotion_id` in `stg_orders`.
The model joins that order to `stg_promotions` through the promotion ID and keeps
order-level financial metrics from `int_order_financials`.

## Columns And Metrics

| Column | Definition |
| --- | --- |
| `order_id` | Primary key for the promoted order. |
| `customer_id` | Customer who placed the promoted order. |
| `order_timestamp` | Timestamp when the order was placed. |
| `country_code` | Market country code for the order. |
| `order_status` | Operational order status. |
| `promotion_id` | Promotion used on the order. |
| `promotion_name` | Human-readable campaign name. |
| `promotion_type` | Type of promotion: percentage, fixed, free delivery, or product discount. |
| `discount_value` | Configured promotion discount value. Interpretation depends on `promotion_type`. |
| `promotion_start_date` | Date when the promotion becomes active. |
| `promotion_end_date` | Date when the promotion stops being active. |
| `promotion_duration_days` | Inclusive calendar days from promotion start through promotion end. |
| `target_segment` | Intended promotion target segment. |
| `minimum_order_value` | Minimum order subtotal needed to qualify. |
| `new_customers_only` | Whether the promotion is restricted to new customers. |
| `order_in_promotion_window` | `true` when the order date is between promotion start and end dates. |
| `order_meets_minimum_value` | `true` when `order_subtotal_amount >= minimum_order_value`. |
| `is_percentage_discount` | `true` when `promotion_type = 'percentage_discount'`. |
| `is_fixed_discount` | `true` when `promotion_type = 'fixed_discount'`. |
| `is_free_delivery` | `true` when `promotion_type = 'free_delivery'`. |
| `is_product_discount` | `true` when `promotion_type = 'product_discount'`. |
| `order_* financial fields` | Same definitions as `int_order_financials`, scoped to promoted orders. |
