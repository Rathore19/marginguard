# stg_promotions

Source CSV: `data/raw/promotions.csv`

Staging model: `marginguard_analytics/models/staging/stg_promotions.sql`

Grain: one row per promotion campaign.

Primary key: `promotion_id`.

Observed raw row count: 15.

## Columns

| Column                | Role             | Definition                                                       |
| --------------------- | ---------------- | ---------------------------------------------------------------- |
| `promotion_id`        | PK               | Unique promotion campaign identifier.                            |
| `promotion_name`      | Attribute        | Human-readable campaign name.                                    |
| `promotion_type`      | Dropdown         | Type of discount or offer configured for the campaign.           |
| `discount_value`      | Measure          | Discount value. Interpretation depends on `promotion_type`.      |
| `start_date`          | Attribute        | Date when the promotion becomes active.                          |
| `end_date`            | Attribute        | Date when the promotion stops being active.                      |
| `target_segment`      | Dropdown         | Intended customer segment for the promotion assignment strategy. |
| `minimum_order_value` | Discrete measure | Minimum order subtotal needed to qualify for the promotion.      |
| `new_customers_only`  | Dropdown         | Whether the promotion is restricted to new customers.            |

## Dropdown And Discrete Options

`promotion_id`

- `PR001`: Profitable Campaign 01.
- `PR002`: Unprofitable Campaign 02.
- `PR003`: Incremental Campaign 03.
- `PR004`: Non Incremental Campaign 04.
- `PR005`: Abuse Prone Campaign 05.
- `PR006`: Unprofitable Campaign 06.
- `PR007`: Profitable Campaign 07.
- `PR008`: Neutral Campaign 08.
- `PR009`: Non Incremental Campaign 09.
- `PR010`: Unprofitable Campaign 10.
- `PR011`: Abuse Prone Campaign 11.
- `PR012`: Abuse Prone Campaign 12.
- `PR013`: Abuse Prone Campaign 13.
- `PR014`: Neutral Campaign 14.
- `PR015`: Neutral Campaign 15.

`promotion_type`

- `percentage_discount`: percentage off the order or eligible item value.
- `fixed_discount`: fixed money amount off the order.
- `free_delivery`: delivery fee discount.
- `product_discount`: product-level discount.

`target_segment`

- `new`: customers treated as new for campaign targeting.
- `regular`: customers with regular shopping behavior.
- `loyal`: customers with loyal shopping behavior.
- `price_sensitive`: customers expected to respond strongly to discounts.
- `at_risk`: customers at risk of lapsing.

`minimum_order_value`

- `15.00`: customer must reach at least 15.00 in order subtotal.
- `25.00`: customer must reach at least 25.00 in order subtotal.

`new_customers_only`

- `true`: only new customers are eligible.
- `false`: customers are not restricted to new accounts.
