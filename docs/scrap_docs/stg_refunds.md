# stg_refunds

Source CSV: `data/raw/refunds.csv`

Staging model: `marginguard_analytics/models/staging/stg_refunds.sql`

Grain: one row per refund event.

Primary key: `refund_id`.

Observed raw row count: 2,347.

## Columns

| Column | Role | Definition |
| --- | --- | --- |
| `refund_id` | PK | Unique refund event identifier. |
| `order_id` | FK | Order receiving the refund. References `stg_orders.order_id`. |
| `customer_id` | FK | Customer associated with the refund. References `stg_customers.customer_id`. |
| `refund_timestamp` | Attribute | Timestamp when the refund event was recorded. |
| `refund_amount` | Measure | Money amount refunded to the customer. |
| `refund_reason` | Dropdown | Reason recorded for the refund request or decision. |
| `refund_status` | Dropdown | Operational status of the refund. |

Current raw data has one refund row per refunded order, but the documented grain
remains one row per refund event.

## Dropdown Options

`refund_reason`

- `missing_items`: one or more ordered items were missing.
- `damaged_items`: one or more ordered items were damaged.
- `late_delivery`: delivery arrived late.
- `wrong_items`: customer received incorrect items.
- `customer_claim`: customer made a general claim that does not fit the other operational reasons.
- `suspected_abuse`: refund was flagged as potentially abusive.

`refund_status`

- `requested`: refund has been requested but not finalized.
- `approved`: refund has been approved.
- `rejected`: refund request has been rejected.
