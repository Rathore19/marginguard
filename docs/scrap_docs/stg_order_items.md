# stg_order_items

Source CSV: `data/raw/order_items.csv`

Staging model: `marginguard_analytics/models/staging/stg_order_items.sql`

Grain: one row per product line item within an order.

Primary key: `order_item_id`.

Observed raw row count: 220,967.

## Columns

| Column | Role | Definition |
| --- | --- | --- |
| `order_item_id` | PK | Unique order line item identifier. |
| `order_id` | FK | Order containing the line item. References `stg_orders.order_id`. |
| `product_id` | FK | Product sold on the line item. References `stg_products.product_id`. |
| `quantity` | Discrete measure | Number of product units sold on the line item. |
| `unit_list_price` | Measure | List price for one product unit at the time of order. |
| `unit_selling_price` | Measure | Actual selling price for one product unit after item-level discounting. |
| `unit_cost` | Measure | Product cost to ShoppingWheels for one unit at the time of order. |

## Discrete Options

`quantity`

- `1`: one unit.
- `2`: two units.
- `3`: three units.
- `4`: four units.
- `5`: five units.
- `6`: six units.
- `7`: seven units.
- `8`: eight units.
- `9`: nine units.
- `10`: ten units.
