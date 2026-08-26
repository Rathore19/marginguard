# stg_promotion_assignments

Source CSV: `data/raw/promotion_assignments.csv`

Staging model: `marginguard_analytics/models/staging/stg_promotion_assignments.sql`

Grain: one row per promotion assigned to a customer.

Primary key: `assignment_id`.

Observed raw row count: 15,000.

## Columns

| Column          | Role      | Definition                                                                    |
| --------------- | --------- | ----------------------------------------------------------------------------- |
| `assignment_id` | PK        | Unique identifier for a customer-promotion assignment.                        |
| `promotion_id`  | FK        | Promotion assigned to the customer. References `stg_promotions.promotion_id`. |
| `customer_id`   | FK        | Customer receiving the promotion. References `stg_customers.customer_id`.     |
| `assigned_at`   | Attribute | Timestamp when the promotion was assigned to the customer.                    |
| `expires_at`    | Attribute | Timestamp when the assignment expires.                                        |
| `was_redeemed`  | Dropdown  | Whether the assigned promotion was used on an order.                          |

## Dropdown Options

`promotion_id`

- Allowed values are the promotion IDs in `stg_promotions`: `PR001` through `PR015`.

`was_redeemed`

- `true`: the customer redeemed the assigned promotion.
- `false`: the customer did not redeem the assigned promotion.
