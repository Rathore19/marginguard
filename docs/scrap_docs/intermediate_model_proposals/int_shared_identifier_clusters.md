# int_shared_identifier_clusters

Status: proposed candidate intermediate model; defer unless abuse-risk mart is next.

## Summary

| Field | Value |
| --- | --- |
| Grain | One row per `identifier_type`, `identifier_value`. |
| Primary key | Composite: `identifier_type`, `identifier_value`. |
| Purpose | Summarize how many customers share each device, address, payment method, or phone number. |
| Inputs | `stg_customer_identifiers`, later optionally `int_customer_promotion_summary`. |
| First consumers | `fct_promotion_abuse_risk`, customer risk explanations, identifier cluster review views. |
| Justification | Business rules say shared identifiers alone do not prove abuse. A separate signal model keeps that nuance visible and reusable. |

## Proposed Columns And Metrics

| Column/metric | Business definition | Formula if applicable | Origin |
| --- | --- | --- | --- |
| `identifier_type` | Type of shared identifier. | Device, delivery address, payment method, phone number. | Taken from `stg_customer_identifiers`. |
| `identifier_value` | Identifier token/value. | Not applicable. | Taken from `stg_customer_identifiers`. |
| `linked_customer_count` | Number of distinct customers sharing the identifier. | `count(distinct customer_id)`. | Proposed generated field. |
| `identifier_record_count` | Number of identifier rows for the value/type. | `count(*)`. | Proposed generated field. |
| `first_seen_at` | Earliest observed timestamp for the identifier cluster. | `min(first_seen_at)`. | Proposed generated field. |
| `last_seen_at` | Latest observed timestamp for the identifier cluster. | `max(first_seen_at)`. | Proposed generated field. |
| `is_shared_identifier` | Whether more than one customer shares the identifier. | `linked_customer_count > 1`. | Proposed generated field. Business-rule approved concept exists: shared identifiers are signals, not proof. |
| `linked_customer_ids` | Review-friendly list of linked customers. | Aggregate customer IDs. | Proposed generated field; may be omitted if wide/list fields are undesirable. |

## Recommendation

Defer until building abuse-risk marts. When implemented, keep the language as
"signal" or "cluster"; do not label customers as abusers from this model alone.
