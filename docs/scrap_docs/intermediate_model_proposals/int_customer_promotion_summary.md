# int_customer_promotion_summary

Status: proposed candidate intermediate model; add when customer targeting or abuse marts are next.

## Summary

| Field | Value |
| --- | --- |
| Grain | One row per `customer_id`, `promotion_id`. |
| Primary key | Composite: `customer_id`, `promotion_id`. |
| Purpose | Summarize each customer's exposure, redemption, and promoted-order behavior for each promotion. |
| Inputs | `int_promotion_assignment_engagement`, `int_promotion_order_context`, `stg_customers`. |
| First consumers | `fct_customer_promotion_behavior`, offer targeting mart, promotion abuse risk mart. |
| Justification | Customer-promotion is the natural reusable grain for targeting: assignment rows are too detailed, campaign rows are too aggregated, and customer-only rows lose campaign specificity. |

## Proposed Columns And Metrics

| Column/metric                                        | Business definition                                   | Formula if applicable                                 | Origin                                                                             |
| ---------------------------------------------------- | ----------------------------------------------------- | ----------------------------------------------------- | ---------------------------------------------------------------------------------- |
| `customer_id`                                        | Customer being summarized.                            | Not applicable.                                       | Taken from assignment/order upstreams.                                             |
| `promotion_id`                                       | Promotion being summarized for the customer.          | Not applicable.                                       | Taken from assignment/order upstreams.                                             |
| `customer_country_code`                              | Customer market.                                      | Not applicable.                                       | Taken from `stg_customers` or `int_promotion_assignment_engagement`.               |
| `is_subscriber`                                      | Whether customer has a delivery subscription.         | Not applicable.                                       | Taken from `stg_customers` or `int_promotion_assignment_engagement`.               |
| `promotion_type`                                     | Promotion mechanism.                                  | Not applicable.                                       | Taken from `int_promotion_assignment_engagement` or `int_promotion_order_context`. |
| `target_segment`                                     | Intended campaign target segment.                     | Not applicable.                                       | Taken from upstream promotion context.                                             |
| `assignment_count`                                   | Number of times the customer received the promotion.  | `count(*)` assignments by customer/promotion.         | Proposed generated field from `int_promotion_assignment_engagement`.               |
| `redeemed_assignment_count`                          | Source-redemeed assignments for customer/promotion.   | `sum(was_redeemed)`.                                  | Proposed generated field. Metric approval needed before canonical use.             |
| `customer_promotion_redemption_rate`                 | Customer-level redemption rate for the promotion.     | `redeemed_assignment_count / assignment_count`.       | Proposed generated field. Metric approval needed before canonical use.             |
| `potential_redeemed_order_count`                     | Assignment-window matching promoted orders.           | `sum(potential_redeemed_order_count)`.                | Proposed generated field from assignment model.                                    |
| `promoted_order_count`                               | Orders placed by customer using the promotion.        | `count(order_id)` from `int_promotion_order_context`. | Proposed generated field.                                                          |
| `promoted_order_discount_amount`                     | Order-level discounts from customer-promotion orders. | `sum(order_discount_amount)`.                         | Proposed generated field. Metric approval needed before canonical use.             |
| `promoted_order_final_amount`                        | Customer payment from customer-promotion orders.      | `sum(order_final_amount)`.                            | Proposed generated field.                                                          |
| `promoted_order_contribution_after_approved_refunds` | Contribution from customer-promotion orders.          | `sum(order_contribution_after_approved_refunds)`.     | Proposed generated field. Metric approval needed before canonical use.             |
| `approved_refund_amount`                             | Approved refunds linked to customer-promotion orders. | `sum(approved_refund_amount)`.                        | Proposed generated field. Metric approval needed before canonical use.             |
| `first_assigned_at`                                  | First time customer received the promotion.           | `min(assigned_at)`.                                   | Proposed generated field.                                                          |
| `last_assigned_at`                                   | Last time customer received the promotion.            | `max(assigned_at)`.                                   | Proposed generated field.                                                          |
| `first_promoted_order_timestamp`                     | First order where customer used the promotion.        | `min(order_timestamp)`.                               | Proposed generated field.                                                          |
| `last_promoted_order_timestamp`                      | Last order where customer used the promotion.         | `max(order_timestamp)`.                               | Proposed generated field.                                                          |

## Recommendation

Add this after the promotion mart if the next questions are customer targeting,
customer profitability by offer, or promotion abuse. Do not add it for a
campaign-only mart.
