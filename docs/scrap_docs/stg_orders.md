# stg_orders

Source CSV: `data/raw/orders.csv`

Staging model: `marginguard_analytics/models/staging/stg_orders.sql`

Grain: one row per customer order.

Primary key: `order_id`.

Observed raw row count: 40,000.

## Columns

| Column | Role | Definition |
| --- | --- | --- |
| `order_id` | PK | Unique order identifier. |
| `customer_id` | FK | Customer who placed the order. References `stg_customers.customer_id`. |
| `order_timestamp` | Attribute | Timestamp when the order was placed. |
| `country_code` | Dropdown | Country where the order belongs. This is named `country` in the raw CSV and `country_code` in staging. |
| `order_status` | Dropdown | Current or final operational status of the order. |
| `promotion_id` | Nullable FK | Promotion used on the order, if any. References `stg_promotions.promotion_id`. |
| `subtotal_amount` | Measure | Product subtotal before order-level discounts and delivery fees. |
| `discount_amount` | Measure | Order-level promotion discount amount. |
| `delivery_fee` | Discrete measure | Delivery amount charged to the customer. |
| `delivery_cost` | Measure | Delivery cost incurred by ShoppingWheels. |
| `final_amount` | Measure | Amount charged to the customer after discount and delivery fee. |

## Dropdown And Discrete Options

`country_code`

- `DE`: Germany.
- `AT`: Austria.
- `NL`: Netherlands.

`order_status`

- `completed`: order completed without a refund status.
- `cancelled`: order was cancelled.
- `partially_refunded`: order had part of its value refunded.
- `fully_refunded`: order had its full applicable value refunded.

`promotion_id`

- Blank/null: no promotion was used on the order.
- `PR001` through `PR015`: promotion campaign used on the order.

`delivery_fee`

- `0.00`: free delivery charged to the customer.
- `2.99`: low delivery fee charged to the customer.
- `3.99`: standard delivery fee charged to the customer.
- `4.99`: high delivery fee charged to the customer.
