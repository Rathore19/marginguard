# Promotion Intermediate Model Proposal

Status: scrap planning note, not project source of truth.

This proposal inspects the available staging/source data and the current
intermediate layer to identify the minimum reusable intermediate models needed
for the first MarginGuard marts around promotions.

Canonical sources remain:

- `docs/business_rules.md` for business logic.
- `docs/metric_definitions.md` for approved metrics and formulas.
- dbt YAML files for model documentation and tests.

No metric definition should be promoted from this scrap note into canonical docs
or dbt models without explicit approval.

## Available Source Shape

| Source area | Raw/staging tables | Current row counts | Promotion relevance |
| --- | --- | ---: | --- |
| Customers | `stg_customers` | 5,000 | Market, subscription, and customer account context. |
| Products | `stg_products` | 300 | Product category, brand type, cost, and list price for discount suitability. |
| Promotions | `stg_promotions` | 15 | Campaign configuration and targeting intent. |
| Assignments | `stg_promotion_assignments` | 15,000 | Offer exposure and redemption flag. |
| Orders | `stg_orders` | 40,000 | Order header values, promotion used, delivery economics, and status. |
| Order items | `stg_order_items` | 220,967 | Product-line revenue, cost, and item discount evidence. |
| Refunds | `stg_refunds` | 2,347 | Refund loss and refund abuse context. |
| Identifiers | `stg_customer_identifiers` | 18,214 | Shared devices, addresses, payment methods, and phone numbers. |

Observed promotion-specific shape:

- 502 orders have a promotion recorded.
- All 15 promotions are used by at least one order.
- 1,058 order item lines are discounted at the item level.
- 1,629 refunds are approved.

## First Few Promotion Marts To Support

| Mart candidate | Main business question | Minimum intermediate support |
| --- | --- | --- |
| `fct_promotion_performance` | Which promotions generated profitable or unprofitable outcomes? | Reuse `int_promotion_performance`. |
| `fct_promoted_order_performance` | What happened on each promoted order? | Reuse `int_promotion_order_context`. |
| `fct_product_discount_performance` | Which products are poor discount candidates? | Reuse `int_order_item_profitability`; consider adding `int_promoted_order_item_context`. |
| `fct_customer_promotion_behavior` | Which customers respond profitably or overuse offers? | Reuse assignment/order models; consider adding `int_customer_promotion_summary`. |
| `fct_promotion_abuse_risk` | Which customer/promotion patterns look suspicious but explainable? | Consider adding `int_shared_identifier_clusters` after business rules are approved. |

## Minimum Intermediate Set

| Model | Status | Grain | PK | Why minimum |
| --- | --- | --- | --- | --- |
| `int_order_financials` | Existing, reuse | One row per order | `order_id` | Provides order economics before promotion joins, preventing repeated item/refund aggregation. |
| `int_promotion_order_context` | Existing, reuse | One row per promoted order | `order_id` | Provides promoted-order facts and promotion configuration. |
| `int_promotion_assignment_engagement` | Existing, reuse | One row per assignment | `assignment_id` | Provides offer exposure and assignment-window order signals. |
| `int_promotion_performance` | Existing, reuse | One row per promotion | `promotion_id` | Provides campaign-level summary without multiplying financial values by assignments. |
| `int_order_item_profitability` | Existing, reuse | One row per order item | `order_item_id` | Provides product-line economics needed for discount candidate analysis. |
| `int_promoted_order_item_context` | Proposed | One row per promoted order item | `order_item_id` | Adds promotion context to product lines only when product/category marts need campaign-aware line analysis. |
| `int_customer_promotion_summary` | Proposed | One row per customer-promotion pair | `customer_id`, `promotion_id` | Reusable customer targeting and abuse foundation without forcing marts to join assignments and promoted orders repeatedly. |
| `int_shared_identifier_clusters` | Proposed, defer unless abuse mart is next | One row per identifier value/type | `identifier_type`, `identifier_value` | Reusable explainable abuse signal; should remain a signal, not proof of abuse. |

## Reports

- [int_order_financials](int_order_financials.md)
- [int_promotion_order_context](int_promotion_order_context.md)
- [int_promotion_assignment_engagement](int_promotion_assignment_engagement.md)
- [int_promotion_performance](int_promotion_performance.md)
- [int_order_item_profitability](int_order_item_profitability.md)
- [int_promoted_order_item_context](int_promoted_order_item_context.md)
- [int_customer_promotion_summary](int_customer_promotion_summary.md)
- [int_shared_identifier_clusters](int_shared_identifier_clusters.md)
