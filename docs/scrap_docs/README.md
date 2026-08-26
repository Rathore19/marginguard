# Staging Table Definitions

These files define the columns exposed by the dbt staging layer. They are based
on the current staging models in `marginguard_analytics/models/staging/` and the
observed values in `data/raw/*.csv`.

The staging layer keeps the same grain as the raw CSVs, casts values into useful
types, and renames `country` to `country_code` in customer and order records.
Hidden ground-truth data is not included.

## Tables

- [stg_customers](stg_customers.md): one row per customer account.
- [stg_products](stg_products.md): one row per product.
- [stg_promotions](stg_promotions.md): one row per promotion campaign.
- [stg_promotion_assignments](stg_promotion_assignments.md): one row per customer-promotion assignment.
- [stg_orders](stg_orders.md): one row per order.
- [stg_order_items](stg_order_items.md): one row per order item.
- [stg_customer_identifiers](stg_customer_identifiers.md): one row per observed customer identifier.
- [stg_refunds](stg_refunds.md): one row per refund event.

## Shared Option Definitions

`country_code`

- `DE`: Germany.
- `AT`: Austria.
- `NL`: Netherlands.

Boolean fields

- `true`: yes, the condition applies.
- `false`: no, the condition does not apply.

---

# Intermediate Promotion Definitions

These definitions describe the reusable intermediate models for promotion
analysis. The models intentionally split order economics, promoted-order
context, assignment engagement, and promotion-level summaries so joins do not
multiply financial values.

## Models

- [int_order_financials](int_order_financials.md): one row per order.
- [int_promotion_order_context](int_promotion_order_context.md): one row per promoted order.
- [int_promotion_assignment_engagement](int_promotion_assignment_engagement.md): one row per promotion assignment.
- [int_promotion_performance](int_promotion_performance.md): one row per promotion campaign.

## Important Modeling Notes

- `order_id`, `assignment_id`, and `promotion_id` are the primary keys for their
  respective grains.
- Assignment-window order metrics are potential redemption signals, not causal
  attribution. The source does not provide a direct assignment-to-order key.
- Campaign financial metrics are aggregated from promoted orders separately from
  assignment counts to avoid double-counting money when customers receive more
  than one assignment.
- Only observable staging data is used. Ground-truth labels are excluded.
