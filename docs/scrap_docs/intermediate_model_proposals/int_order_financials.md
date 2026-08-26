# int_order_financials

Status: existing intermediate model; reuse, do not duplicate.

## Summary

| Field | Value |
| --- | --- |
| Grain | One row per `order_id`. |
| Primary key | `order_id`. |
| Purpose | Centralize order-level financial calculations before any promotion-specific joins. |
| Inputs | `stg_orders`, `stg_order_items`, `stg_refunds`. |
| First consumers | `fct_promotion_performance`, `fct_promoted_order_performance`, `fct_customer_promotion_behavior`, refund-loss marts. |
| Justification | Prevents repeated joins from orders to item lines and refunds. Keeps order money at order grain before promotion aggregation. |

## Columns And Metrics

| Column/metric | Business definition | Formula if applicable | Origin |
| --- | --- | --- | --- |
| `order_id` | Unique order identifier. | Not applicable. | Taken from `stg_orders`. |
| `customer_id` | Customer that placed the order. | Not applicable. | Taken from `stg_orders`. |
| `order_timestamp` | Timestamp when the order was placed. | Not applicable. | Taken from `stg_orders`. |
| `country_code` | Market country code for the order. | Not applicable. | Taken from `stg_orders`. |
| `order_status` | Operational order status. | Not applicable. | Taken from `stg_orders`. |
| `order_promotion_id` | Promotion recorded on the order header, if any. | Not applicable. | Renamed from `stg_orders.promotion_id`. |
| `has_promotion` | Whether the order used a promotion. | `order_promotion_id is not null`. | Generated in model. |
| `is_non_cancelled_order` | Whether the order was not cancelled. | `order_status <> 'cancelled'`. | Generated in model. |
| `has_refund_status` | Whether the order header indicates partial or full refund. | `order_status in ('partially_refunded', 'fully_refunded')`. | Generated in model. |
| `order_line_item_count` | Number of order-item rows in the order. | `count(*)` by `order_id`. | Generated from `stg_order_items`. |
| `order_total_quantity` | Total product units in the order. | `sum(quantity)`. | Generated from `stg_order_items`. |
| `order_list_revenue` | Product value before item-level discounts. | `sum(quantity * unit_list_price)`. | Generated from `stg_order_items`. |
| `order_product_revenue` | Product revenue after item-level discounts. | `sum(quantity * unit_selling_price)`. | Generated from `stg_order_items`. |
| `order_product_cost` | Product cost to ShoppingWheels. | `sum(quantity * unit_cost)`. | Generated from `stg_order_items`. |
| `order_product_discount` | Item-level discount embedded in product selling prices. | `sum(quantity * (unit_list_price - unit_selling_price))`. | Generated from `stg_order_items`. |
| `order_gross_profit` | Product profit before order-level discounts, delivery, and refunds. | `order_product_revenue - order_product_cost`. | Generated in model. |
| `order_subtotal_amount` | Header subtotal before order-level discounts and delivery fees. | Not applicable. | Taken from `stg_orders`. |
| `order_discount_amount` | Order-level promotion discount. | Not applicable. | Taken from `stg_orders`. |
| `order_discount_rate` | Share of subtotal removed by order-level discount. | `order_discount_amount / order_subtotal_amount`; null when subtotal is zero. | Generated in model. Metric approval needed before canonical use. |
| `order_delivery_fee` | Delivery fee charged to customer. | Not applicable. | Taken from `stg_orders`. |
| `order_delivery_cost` | Delivery cost incurred by ShoppingWheels. | Not applicable. | Taken from `stg_orders`. |
| `order_delivery_contribution` | Delivery economics before refunds. | `order_delivery_fee - order_delivery_cost`. | Generated in model; already conceptually defined in metric docs. |
| `order_final_amount` | Final customer payment after discount and delivery fee. | `subtotal_amount - discount_amount + delivery_fee`. | Taken from `stg_orders`; formula defined in business rules. |
| `refund_event_count` | Refund rows linked to the order. | `count(*)` from refunds by order. | Generated from `stg_refunds`. |
| `total_refund_amount` | All refund amounts regardless of status. | `sum(refund_amount)`. | Generated from `stg_refunds`. |
| `approved_refund_amount` | Approved refund amount only. | `sum(refund_amount where refund_status = 'approved')`. | Generated from `stg_refunds`. Metric approval needed before canonical use. |
| `order_contribution_before_refunds` | Initial order contribution before refunds. | `product revenue - product cost - discount + delivery fee - delivery cost`. | Generated in model; canonical metric exists as an initial estimate. |
| `order_contribution_after_approved_refunds` | Order contribution after approved refunds. | `order_contribution_before_refunds - approved_refund_amount`. | Generated in model. Metric approval needed before canonical use. |

## Recommendation

Keep this model. It is the main reusable order economics foundation for
promotion marts and should not be duplicated in marts.
