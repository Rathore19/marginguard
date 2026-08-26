# int_order_financials

Grain: one row per `order_id`.

Primary key: `order_id`.

Purpose: provide reusable order-level economics before promotion-specific joins.

## Columns And Metrics

| Column                                      | Definition                                                                                                       |
| ------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `order_id`                                  | Primary key for the order.                                                                                       |
| `customer_id`                               | Customer who placed the order.                                                                                   |
| `order_timestamp`                           | Timestamp when the order was placed.                                                                             |
| `country_code`                              | Market country code for the order.                                                                               |
| `order_status`                              | Operational order status.                                                                                        |
| `order_promotion_id`                        | Promotion used on the order, if any.                                                                             |
| `has_promotion`                             | `true` when `order_promotion_id` is not null.                                                                    |
| `is_non_cancelled_order`                    | `true` when `order_status` is not `cancelled`.                                                                   |
| `has_refund_status`                         | `true` when `order_status` is `partially_refunded` or `fully_refunded`.                                          |
| `order_line_item_count`                     | Count of item rows on the order.                                                                                 |
| `order_total_quantity`                      | Sum of item quantities on the order.                                                                             |
| `order_list_revenue`                        | `sum(quantity * unit_list_price)`. Product value before item-level discounts.                                    |
| `order_product_revenue`                     | `sum(quantity * unit_selling_price)`. Product revenue after item-level discounts.                                |
| `order_product_cost`                        | `sum(quantity * unit_cost)`. Cost of goods sold for the order.                                                   |
| `order_product_discount`                    | `sum(quantity * (unit_list_price - unit_selling_price))`. Item-level discount.                                   |
| `order_gross_profit`                        | `order_product_revenue - order_product_cost`. Product profit before order discounts, delivery, and refunds.      |
| `order_subtotal_amount`                     | Order header subtotal before order-level discounts and delivery fees.                                            |
| `order_discount_amount`                     | Order-level promotion discount from the order header.                                                            |
| `order_discount_rate`                       | `order_discount_amount / order_subtotal_amount`; null when subtotal is zero.                                     |
| `order_delivery_fee`                        | Delivery fee charged to the customer.                                                                            |
| `order_delivery_cost`                       | Delivery cost incurred by ShoppingWheels.                                                                        |
| `order_delivery_contribution`               | `order_delivery_fee - order_delivery_cost`.                                                                      |
| `order_final_amount`                        | Final amount charged to the customer.                                                                            |
| `refund_event_count`                        | Count of refund rows linked to the order.                                                                        |
| `total_refund_amount`                       | Sum of all refund amounts for the order, regardless of status.                                                   |
| `approved_refund_amount`                    | Sum of refund amounts where `refund_status = 'approved'`.                                                        |
| `approved_refund_count`                     | Count of approved refund events.                                                                                 |
| `requested_refund_count`                    | Count of requested refund events.                                                                                |
| `rejected_refund_count`                     | Count of rejected refund events.                                                                                 |
| `order_contribution_before_refunds`         | `order_product_revenue - order_product_cost - order_discount_amount + order_delivery_fee - order_delivery_cost`. |
| `order_contribution_after_approved_refunds` | `order_contribution_before_refunds - approved_refund_amount`.                                                    |
