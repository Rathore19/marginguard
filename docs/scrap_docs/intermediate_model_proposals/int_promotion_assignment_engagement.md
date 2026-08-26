# int_promotion_assignment_engagement

Status: existing intermediate model; reuse, do not duplicate.

## Summary

| Field | Value |
| --- | --- |
| Grain | One row per `assignment_id`. |
| Primary key | `assignment_id`. |
| Purpose | Combine promotion assignment, customer context, and potential assignment-window order activity. |
| Inputs | `stg_promotion_assignments`, `stg_promotions`, `stg_customers`, `int_promotion_order_context`. |
| First consumers | Customer offer behavior mart, campaign engagement mart, abuse-risk mart. |
| Justification | Preserves assignment grain and avoids treating assignment-to-order matching as a direct source key. |

## Columns And Metrics

| Column/metric | Business definition | Formula if applicable | Origin |
| --- | --- | --- | --- |
| `assignment_id` | Unique promotion assignment. | Not applicable. | Taken from `stg_promotion_assignments`. |
| `promotion_id` | Promotion assigned to customer. | Not applicable. | Taken from `stg_promotion_assignments`. |
| `customer_id` | Customer receiving assignment. | Not applicable. | Taken from `stg_promotion_assignments`. |
| `assigned_at` | Timestamp assignment begins. | Not applicable. | Taken from `stg_promotion_assignments`. |
| `expires_at` | Timestamp assignment expires. | Not applicable. | Taken from `stg_promotion_assignments`. |
| `assignment_window_days` | Inclusive assignment window length. | `date_diff(day, assigned_at, expires_at) + 1`. | Generated in model. |
| `was_redeemed` | Source redemption flag. | Not applicable. | Taken from `stg_promotion_assignments`. |
| `promotion_* fields` | Campaign configuration. | Not applicable. | Taken from `stg_promotions`. |
| `customer_* fields` | Customer account context. | Not applicable. | Taken from `stg_customers`. |
| `potential_redeemed_order_count` | Matching promoted orders for same customer and promotion during assignment window. | `count(order_id)` after customer/promotion/window match. | Generated in model. Not direct attribution. |
| `has_potential_redeemed_order` | Whether a matching promoted order exists in the assignment window. | `potential_redeemed_order_count > 0`. | Generated in model. |
| `first_potential_redeemed_order_timestamp` | Earliest matching promoted order during assignment window. | `min(order_timestamp)`. | Generated from `int_promotion_order_context`. |
| `last_potential_redeemed_order_timestamp` | Latest matching promoted order during assignment window. | `max(order_timestamp)`. | Generated from `int_promotion_order_context`. |
| `potential_redeemed_discount_amount` | Discount amount from matching assignment-window promoted orders. | `sum(order_discount_amount)`. | Generated from `int_promotion_order_context`. Metric approval needed before canonical use. |
| `potential_redeemed_final_amount` | Customer payment from matching assignment-window promoted orders. | `sum(order_final_amount)`. | Generated from `int_promotion_order_context`. |
| `potential_redeemed_contribution_after_approved_refunds` | Contribution from matching assignment-window promoted orders. | `sum(order_contribution_after_approved_refunds)`. | Generated from `int_promotion_order_context`. Metric approval needed before canonical use. |

## Recommendation

Keep this model. It should be reused for assignment and customer-facing promotion
marts. Do not use it to claim causal assignment attribution without additional
business rules.
