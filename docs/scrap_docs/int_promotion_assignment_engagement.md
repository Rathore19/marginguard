# int_promotion_assignment_engagement

Grain: one row per `assignment_id`.

Primary key: `assignment_id`.

Purpose: enrich each promotion assignment with promotion, customer, and
assignment-window order activity.

## Record Definition

A record is a promotion assigned to one customer. The model preserves the source
assignment grain from `stg_promotion_assignments`.

Order activity is matched when the same customer uses the same promotion between
`assigned_at` and `expires_at`. Because the source does not provide a direct
assignment-to-order key, these fields are named `potential_redeemed_*`.

## Columns And Metrics

| Column | Definition |
| --- | --- |
| `assignment_id` | Primary key for the promotion assignment. |
| `promotion_id` | Promotion assigned to the customer. |
| `customer_id` | Customer receiving the assignment. |
| `assigned_at` | Timestamp when the promotion was assigned. |
| `expires_at` | Timestamp when the assignment expires. |
| `assignment_window_days` | Inclusive calendar days from assignment through expiration. |
| `was_redeemed` | Source flag indicating whether the assignment was redeemed. |
| `promotion_* fields` | Promotion configuration fields from `stg_promotions`. |
| `customer_* fields` | Customer context fields from `stg_customers`. |
| `potential_redeemed_order_count` | Count of matching customer-promotion orders during the assignment window. |
| `has_potential_redeemed_order` | `true` when `potential_redeemed_order_count > 0`. |
| `first_potential_redeemed_order_timestamp` | Earliest matching order timestamp in the assignment window. |
| `last_potential_redeemed_order_timestamp` | Latest matching order timestamp in the assignment window. |
| `potential_redeemed_discount_amount` | Sum of order-level discounts from matching assignment-window orders. |
| `potential_redeemed_final_amount` | Sum of final customer payments from matching assignment-window orders. |
| `potential_redeemed_contribution_after_approved_refunds` | Sum of contribution after approved refunds from matching assignment-window orders. |
