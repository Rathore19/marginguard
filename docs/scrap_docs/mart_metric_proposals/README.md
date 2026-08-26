# Promotion Metrics Implementation Review

Status: scrap planning note, not project source of truth.

This review maps the requested promotion metrics to the current MarginGuard
models and source data. Canonical metric definitions still belong in
`docs/metric_definitions.md`, and any changes there require explicit approval.

## Outcome

One mart was added for the high-confidence computable campaign metrics:

- `marginguard_analytics/models/marts/promotion/fct_promotion_campaign_metrics.sql`

No new intermediate model was added. The current intermediate layer already has
the minimum campaign-level foundation through `int_promotion_performance`.

## Requested Metric Readiness

| Requested metric | Current status | Current model support | Action taken |
| --- | --- | --- | --- |
| `Promotion Revenue` | Computable with high confidence as product revenue from promoted orders. | `int_promotion_performance.promoted_order_product_revenue`. | Added to mart as `promotion_revenue`. |
| `Promotion Conversion Rate` | Ambiguous. Could mean assigned customers who order, assigned offers redeemed, or visitors converted. | Assignment and order data exist, but no approved definition. | Not modeled; question needed. |
| `Promotion Lift` | Not defined and needs a baseline/control method. | Orders and promotions exist, but no approved baseline. | Not modeled; question needed. |
| `Discount Rate` | Computable for promoted orders. | `promoted_order_discount_amount`, `promoted_order_list_revenue`. | Added to mart as `promotion_discount_rate`. |
| `Coupon Redemption Rate` | Defined as promotion redemption rate in metric docs. | `int_promotion_performance.assignment_redemption_rate`. | Added to mart as `coupon_redemption_rate`. |
| `Incremental Revenue` | Not finalized; requires incrementality definition. | Raw data has planted labels but normal models cannot use them. | Not modeled; question needed. |
| `Cannibalization Rate` | Not defined. | No baseline/non-promoted substitution logic exists. | Not modeled; question needed. |
| `Average Order Value (AOV)` | Computable as an order average, but not yet canonical in metric docs. | `promoted_order_final_amount`, `promoted_order_count`. | Added to mart as `average_order_value`. |
| `Gross Margin` | Gross margin percentage is defined in metric docs; promotion aggregate version is computable. | `promoted_order_gross_profit`, `promoted_order_product_revenue`. | Added to mart as `gross_margin`. |
| `Profit Margin` | Ambiguous; project distinguishes gross profit and contribution. | Contribution fields exist but no approved margin denominator. | Not modeled; question needed. |
| `Return Rate` | Ambiguous; likely refund/return status rate in this dataset. | Refund statuses and refund amounts exist. | Added diagnostic field `promoted_order_return_status_rate`; canonical definition still needs approval. |
| `Customer Acquisition Cost (CAC)` | Not computable from current sources. | No marketing spend or acquisition cost source. | Not modeled; data source needed. |
| `Return on Ad Spend (ROAS)` | Not computable from current sources. | No ad spend source. | Not modeled; data source needed. |
| `Repeat Purchase Rate` | Explicitly not finalized in metric docs. | Customer order history exists. | Not modeled; question needed. |
| `Retention Rate` | Not defined. | Customer order history exists, but no retention window/cohort rule. | Not modeled; question needed. |
| `Revenue per Visitor (RPV)` | Not computable from current sources. | No visitor/session source. | Not modeled; data source needed. |

## Open Business Questions

| Metric | Question | Suggested stakeholder |
| --- | --- | --- |
| `Promotion Conversion Rate` | Should conversion be `redeemed assignments / assignments`, `customers with promoted orders / assigned customers`, or visitor/session conversion? | CRM/Promotions manager, lifecycle marketing analyst. |
| `Promotion Lift` | What is the comparison baseline: pre/post, matched non-promoted customers, non-promo orders during same period, or synthetic control? | Pricing analytics lead, data science lead. |
| `Incremental Revenue` | Should incremental revenue measure revenue above customer baseline, above campaign-period control, or only first-order incremental behavior? | Finance analytics owner, pricing/product analytics lead. |
| `Cannibalization Rate` | What is being cannibalized: full-price orders, non-promoted products, existing demand, or future orders? | Pricing strategy lead, category manager. |
| `Profit Margin` | Should margin use gross profit, contribution before refunds, or contribution after approved refunds? What denominator should be used? | Finance controller, margin analytics owner. |
| `Return Rate` | Should returns mean any refund status, approved refunds only, refund amount over revenue, or returned orders over orders? | Customer operations/refunds owner, finance. |
| `CAC` | Which cost source should be used: paid media spend, campaign cost, offer cost, or all acquisition costs? | Growth marketing finance, acquisition marketing owner. |
| `ROAS` | Which revenue should be attributed to ad spend and over what attribution window? | Performance marketing owner, finance analytics. |
| `Repeat Purchase Rate` | What repeat window should count: 7, 14, 30, 60, or 90 days after first/promotional order? | Lifecycle marketing, retention analytics. |
| `Retention Rate` | Which cohort and window define retained: account creation cohort, first order cohort, first promo order cohort? | Retention/product analytics lead. |
| `RPV` | What source defines visitors and sessions, and should revenue be order product revenue or final customer payment? | Web/product analytics owner. |

## Next Recommended Business Decision

Decide whether the first official mart should be campaign-finance only or should
also include customer behavior metrics. If it stays campaign-finance only, the
new `fct_promotion_campaign_metrics` mart is enough for the first slice.
