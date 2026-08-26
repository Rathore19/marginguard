# int_promotion_performance

Grain: one row per `promotion_id`.

Primary key: `promotion_id`.

Purpose: summarize promotion assignment engagement and promoted-order economics
for campaign analysis.

## Record Definition

A record is one configured promotion campaign. Assignment metrics are aggregated
from `int_promotion_assignment_engagement`; financial metrics are aggregated
from `int_promotion_order_context`. These two summaries are joined only after
aggregation to avoid multiplying financial values by assignment rows.

## Columns And Metrics

| Column | Definition |
| --- | --- |
| `promotion_id` | Primary key for the promotion campaign. |
| `promotion_name` | Human-readable campaign name. |
| `promotion_type` | Type of promotion. |
| `discount_value` | Configured promotion discount value. |
| `promotion_start_date` | Date when the promotion becomes active. |
| `promotion_end_date` | Date when the promotion stops being active. |
| `promotion_duration_days` | Inclusive calendar days from promotion start through promotion end. |
| `target_segment` | Intended customer segment for the promotion. |
| `minimum_order_value` | Minimum order subtotal needed to qualify. |
| `new_customers_only` | Whether the promotion is restricted to new customers. |
| `assignment_count` | Count of promotion assignment rows. |
| `assigned_customer_count` | Count of distinct customers assigned the promotion. |
| `redeemed_assignment_count` | Count of assignments where `was_redeemed = true`. |
| `assignment_redemption_rate` | `redeemed_assignment_count / assignment_count`; null when there are no assignments. |
| `assignment_with_potential_order_count` | Count of assignments with at least one matching customer-promotion order during the assignment window. |
| `promoted_order_count` | Count of order headers that used the promotion. |
| `promoted_order_customer_count` | Count of distinct customers with promoted orders. |
| `non_cancelled_promoted_order_count` | Count of promoted orders where status is not `cancelled`. |
| `promoted_order_with_refund_status_count` | Count of promoted orders with `partially_refunded` or `fully_refunded` status. |
| `promoted_order_list_revenue` | Sum of product list-price value across promoted orders. |
| `promoted_order_product_revenue` | Sum of product selling-price revenue across promoted orders. |
| `promoted_order_product_cost` | Sum of product cost across promoted orders. |
| `promoted_order_product_discount` | Sum of item-level product discounts across promoted orders. |
| `promoted_order_gross_profit` | `promoted_order_product_revenue - promoted_order_product_cost`. |
| `promoted_order_discount_amount` | Sum of order-level discount amount across promoted orders. |
| `promoted_order_delivery_fee` | Sum of delivery fees charged across promoted orders. |
| `promoted_order_delivery_cost` | Sum of delivery costs incurred across promoted orders. |
| `promoted_order_delivery_contribution` | `promoted_order_delivery_fee - promoted_order_delivery_cost`. |
| `promoted_order_final_amount` | Sum of final customer payment across promoted orders. |
| `promoted_order_approved_refund_amount` | Sum of approved refund amounts across promoted orders. |
| `promoted_order_contribution_before_refunds` | Sum of contribution before approved refunds across promoted orders. |
| `promoted_order_contribution_after_approved_refunds` | Sum of contribution after approved refunds across promoted orders. |
| `avg_discount_amount_per_promoted_order` | `promoted_order_discount_amount / promoted_order_count`; null when there are no promoted orders. |
| `avg_contribution_after_approved_refunds_per_promoted_order` | `promoted_order_contribution_after_approved_refunds / promoted_order_count`; null when there are no promoted orders. |
