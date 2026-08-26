# stg_customer_identifiers

Source CSV: `data/raw/customer_identifiers.csv`

Staging model: `marginguard_analytics/models/staging/stg_customer_identifiers.sql`

Grain: one row per observed customer identifier.

Primary key: `identifier_id`.

Observed raw row count: 18,214.

## Columns

| Column             | Role      | Definition                                                                              |
| ------------------ | --------- | --------------------------------------------------------------------------------------- |
| `identifier_id`    | PK        | Unique identifier record ID.                                                            |
| `customer_id`      | FK        | Customer linked to the identifier. References `stg_customers.customer_id`.              |
| `identifier_type`  | Dropdown  | Type of identifier observed for the customer.                                           |
| `identifier_value` | Attribute | Raw identifier value, such as a device, address, payment method, or phone number token. |
| `first_seen_at`    | Attribute | Timestamp when the identifier was first observed for that customer.                     |

## Dropdown Options

`identifier_type`

- `device`: customer device identifier.
- `delivery_address`: delivery address identifier.
- `payment_method`: payment method identifier.
- `phone_number`: phone number identifier.

Shared identifier values can indicate related customer accounts, but they do not
prove promotion abuse on their own.
