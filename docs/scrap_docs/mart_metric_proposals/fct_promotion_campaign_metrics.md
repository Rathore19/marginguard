# fct_promotion_campaign_metrics

Status: dbt mart added; scrap documentation only.

## Summary

| Field         | Value                                                                                                                                                                               |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Grain         | One row per `promotion_id`.                                                                                                                                                         |
| Primary key   | `promotion_id`.                                                                                                                                                                     |
| Purpose       | Expose high-confidence computable promotion campaign metrics for the first MarginGuard marts.                                                                                       |
| Inputs        | `int_promotion_performance`.                                                                                                                                                        |
| Consumers     | Campaign scorecards, promotion comparison marts, early pricing analytics views.                                                                                                     |
| Justification | Existing intermediate model already aggregates assignments and promoted-order economics safely. The mart is a thin business-facing layer and does not duplicate intermediate logic. |

## Columns And Metrics

| Column/metric                                        | Business definition                                                      | Formula if applicable                                                                                 | Origin                                                                   |
| ---------------------------------------------------- | ------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| `promotion_id`                                       | Unique promotion campaign.                                               |                                                                                                       | Taken from `int_promotion_performance`.                                  |
| `promotion_name`                                     | Human-readable campaign name.                                            |                                                                                                       | Taken from `int_promotion_performance`.                                  |
| `promotion_type`                                     | Campaign mechanism.                                                      | Percentage discount, fixed discount, free delivery, or product discount.                              | Taken from `int_promotion_performance`.                                  |
| `discount_value`                                     | Configured discount value.                                               | Interpretation depends on `promotion_type`.                                                           | Taken from `int_promotion_performance`.                                  |
| `promotion_start_date`                               | Campaign active start date.                                              | Not applicable.                                                                                       | Taken from `int_promotion_performance`.                                  |
| `promotion_end_date`                                 | Campaign active end date.                                                | Not applicable.                                                                                       | Taken from `int_promotion_performance`.                                  |
| `promotion_duration_days`                            | Inclusive active campaign length.                                        | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `target_segment`                                     | Intended target segment.                                                 | Not applicable.                                                                                       | Taken from `int_promotion_performance`.                                  |
| `minimum_order_value`                                | Minimum order subtotal required for campaign qualification.              | Not applicable.                                                                                       | Taken from `int_promotion_performance`.                                  |
| `new_customers_only`                                 | Whether promotion is restricted to new customers.                        | Not applicable.                                                                                       | Taken from `int_promotion_performance`.                                  |
| `assignment_count`                                   | Number of promotion assignment rows.                                     | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `assigned_customer_count`                            | Distinct customers assigned the campaign.                                | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `redeemed_assignment_count`                          | Assignments where `was_redeemed` is true.                                | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `coupon_redemption_rate`                             | Share of assigned coupons/offers redeemed.                               | `redeemed_assignment_count / assignment_count`; sourced from upstream `assignment_redemption_rate`.   | Renamed from `int_promotion_performance.assignment_redemption_rate`.     |
| `promoted_order_count`                               | Orders that used the promotion.                                          | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_customer_count`                      | Distinct customers with promoted orders.                                 | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `non_cancelled_promoted_order_count`                 | Promoted orders not cancelled.                                           | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_with_refund_status_count`            | Promoted orders marked as partially or fully refunded.                   | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promotion_revenue`                                  | Product revenue from orders using the promotion.                         | `promoted_order_product_revenue`.                                                                     | Renamed from `int_promotion_performance.promoted_order_product_revenue`. |
| `promoted_order_list_revenue`                        | Product list-price value across promoted orders.                         | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_product_revenue`                     | Product selling-price revenue across promoted orders.                    | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_product_cost`                        | Product cost across promoted orders.                                     | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_product_discount`                    | Item-level product discount across promoted orders.                      | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_gross_profit`                        | Product revenue less product cost across promoted orders.                | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_discount_amount`                     | Order-level discount amount across promoted orders.                      | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promotion_discount_rate`                            | Share of promoted order list revenue given away as order-level discount. | `promoted_order_discount_amount / promoted_order_list_revenue`; null when list revenue is zero.       | Generated in mart. Canonical approval recommended before broad use.      |
| `average_order_value`                                | Average final customer payment per promoted order.                       | `promoted_order_final_amount / promoted_order_count`; null when no promoted orders exist.             | Generated in mart. Canonical approval recommended before broad use.      |
| `gross_margin`                                       | Share of promoted product revenue left after product cost.               | `promoted_order_gross_profit / promoted_order_product_revenue`; null when product revenue is zero.    | Generated in mart from canonical gross margin concept.                   |
| `promoted_order_return_status_rate`                  | Share of promoted orders with refund-related order status.               | `promoted_order_with_refund_status_count / promoted_order_count`; null when no promoted orders exist. | Generated in mart as diagnostic. Canonical return-rate approval needed.  |
| `promoted_order_delivery_fee`                        | Delivery fees charged across promoted orders.                            | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_delivery_cost`                       | Delivery costs incurred across promoted orders.                          | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_delivery_contribution`               | Delivery fees less delivery costs across promoted orders.                | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_final_amount`                        | Final customer payment across promoted orders.                           | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_approved_refund_amount`              | Approved refund amount across promoted orders.                           | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_contribution_before_refunds`         | Contribution before approved refunds across promoted orders.             | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |
| `promoted_order_contribution_after_approved_refunds` | Contribution after approved refunds across promoted orders.              | Already generated upstream.                                                                           | Taken from `int_promotion_performance`.                                  |

## Explicit Exclusions

The mart does not compute the following until definitions/data are approved:

- `promotion_conversion_rate`
- `promotion_lift`
- `incremental_revenue`
- `cannibalization_rate`
- `profit_margin`
- `customer_acquisition_cost`
- `return_on_ad_spend`
- `repeat_purchase_rate`
- `retention_rate`
- `revenue_per_visitor`
