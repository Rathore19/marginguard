# int_promotion_performance

Status: existing intermediate model; reuse, do not duplicate.

## Summary

| Field | Value |
| --- | --- |
| Grain | One row per `promotion_id`. |
| Primary key | `promotion_id`. |
| Purpose | Summarize campaign assignment engagement and promoted-order economics. |
| Inputs | `stg_promotions`, `int_promotion_assignment_engagement`, `int_promotion_order_context`. |
| First consumers | `fct_promotion_performance`, executive campaign scorecards, promotion comparison views. |
| Justification | Aggregates assignments and orders separately before joining so campaign money is not multiplied by assignment rows. |

## Columns And Metrics

| Column/metric | Business definition | Formula if applicable | Origin |
| --- | --- | --- | --- |
| `promotion_id` | Unique campaign. | Not applicable. | Taken from `stg_promotions`. |
| `promotion_name` | Human-readable campaign name. | Not applicable. | Taken from `stg_promotions`. |
| `promotion_type` | Promotion mechanism. | Not applicable. | Taken from `stg_promotions`. |
| `discount_value` | Configured discount value. | Interpretation depends on `promotion_type`. | Taken from `stg_promotions`. |
| `promotion_duration_days` | Inclusive active campaign length. | `date_diff(day, start_date, end_date) + 1`. | Generated in model. |
| `target_segment` | Intended campaign segment. | Not applicable. | Taken from `stg_promotions`. |
| `minimum_order_value` | Minimum subtotal for qualification. | Not applicable. | Taken from `stg_promotions`. |
| `new_customers_only` | Whether campaign targets only new customers. | Not applicable. | Taken from `stg_promotions`. |
| `assignment_count` | Assignment rows for campaign. | `count(*)`. | Generated from `int_promotion_assignment_engagement`. |
| `assigned_customer_count` | Distinct assigned customers. | `count(distinct customer_id)`. | Generated from `int_promotion_assignment_engagement`. |
| `redeemed_assignment_count` | Assignments with source redeemed flag. | `sum(case when was_redeemed then 1 else 0 end)`. | Generated from `int_promotion_assignment_engagement`. |
| `assignment_redemption_rate` | Share of assignments redeemed. | `redeemed_assignment_count / assignment_count`. | Generated in model; canonical metric exists as promotion redemption rate concept. |
| `assignment_with_potential_order_count` | Assignments with matching customer-promotion order during assignment window. | `sum(has_potential_redeemed_order)`. | Generated from `int_promotion_assignment_engagement`. |
| `promoted_order_count` | Orders that used campaign. | `count(*)`. | Generated from `int_promotion_order_context`. |
| `promoted_order_customer_count` | Distinct customers with promoted orders. | `count(distinct customer_id)`. | Generated from `int_promotion_order_context`. |
| `non_cancelled_promoted_order_count` | Promoted orders not cancelled. | `sum(is_non_cancelled_order)`. | Generated from `int_promotion_order_context`. |
| `promoted_order_* financial fields` | Campaign-level sums of promoted-order financials. | `sum(order_* metric)` by promotion. | Generated from `int_promotion_order_context`. Metric approval needed for canonical campaign metrics. |
| `avg_discount_amount_per_promoted_order` | Average order-level discount for promoted orders. | `promoted_order_discount_amount / promoted_order_count`. | Generated in model. Metric approval needed before canonical use. |
| `avg_contribution_after_approved_refunds_per_promoted_order` | Average contribution after approved refunds per promoted order. | `promoted_order_contribution_after_approved_refunds / promoted_order_count`. | Generated in model. Metric approval needed before canonical use. |

## Recommendation

Keep this model for the first promotion mart. It is already the correct grain
for campaign scorecards.
