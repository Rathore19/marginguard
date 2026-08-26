# stg_customers

Source CSV: `data/raw/customers.csv`

Staging model: `marginguard_analytics/models/staging/stg_customers.sql`

Grain: one row per customer account.

Primary key: `customer_id`.

Observed raw row count: 5,000.

## Columns

| Column                    | Role      | Definition                                                                                                        |
| ------------------------- | --------- | ----------------------------------------------------------------------------------------------------------------- |
| `customer_id`             | PK        | Unique customer account identifier.                                                                               |
| `created_at`              | Attribute | Timestamp when the customer account was created.                                                                  |
| `country_code`            | Dropdown  | Country where the customer account belongs. This is named `country` in the raw CSV and `country_code` in staging. |
| `is_subscriber`           | Dropdown  | Whether the customer has a free-delivery subscription.                                                            |
| `subscription_start_date` | Attribute | Timestamp when the subscription started. Null when `is_subscriber` is `false`.                                    |

## Dropdown Options

`country_code`

- `DE`: Germany.
- `AT`: Austria.
- `NL`: Netherlands.

`is_subscriber`

- `true`: the customer has a subscription.
- `false`: the customer does not have a subscription.
