/*
Grain: one row per assignment_id.
Unique key: assignment_id.
This model enriches each promotion assignment with promotion and customer
context plus order activity for the same customer and promotion during the
assignment window. Matching orders are potential assignment-window redemptions;
they are useful for analysis but should not be treated as definitive causal
attribution when assignment windows overlap.
*/

with assignments as (

    select
        assignment_id
        , promotion_id
        , customer_id
        , assigned_at
        , expires_at
        , was_redeemed
    from {{ ref('stg_promotion_assignments') }}

)

, promotions as (

    select
        promotion_id
        , promotion_name
        , promotion_type
        , discount_value
        , start_date
        , end_date
        , target_segment
        , minimum_order_value
        , new_customers_only
    from {{ ref('stg_promotions') }}

)

, customers as (

    select
        customer_id
        , created_at as customer_created_at
        , country_code as customer_country_code
        , is_subscriber
        , subscription_start_date
    from {{ ref('stg_customers') }}

)

, assignment_order_rollup as (

    select
        assignments.assignment_id
        , count(promotion_orders.order_id) as potential_redeemed_order_count
        , min(promotion_orders.order_timestamp) as first_potential_redeemed_order_timestamp
        , max(promotion_orders.order_timestamp) as last_potential_redeemed_order_timestamp
        , cast(coalesce(sum(promotion_orders.order_discount_amount), 0) as decimal(18, 2)) as potential_redeemed_discount_amount
        , cast(coalesce(sum(promotion_orders.order_final_amount), 0) as decimal(18, 2)) as potential_redeemed_final_amount
        , cast(coalesce(sum(promotion_orders.order_contribution_after_approved_refunds), 0) as decimal(18, 2)) as potential_redeemed_contribution_after_approved_refunds
    from assignments
    left join {{ ref('int_promotion_order_context') }} as promotion_orders
        on assignments.customer_id = promotion_orders.customer_id
        and assignments.promotion_id = promotion_orders.promotion_id
        and promotion_orders.order_timestamp >= assignments.assigned_at
        and promotion_orders.order_timestamp <= assignments.expires_at
    group by assignments.assignment_id

)

, assignment_engagement as (

    select
        assignments.assignment_id
        , assignments.promotion_id
        , assignments.customer_id
        , assignments.assigned_at
        , assignments.expires_at
        , date_diff('day', cast(assignments.assigned_at as date), cast(assignments.expires_at as date)) + 1 as assignment_window_days
        , assignments.was_redeemed
        , promotions.promotion_name
        , promotions.promotion_type
        , promotions.discount_value
        , promotions.start_date as promotion_start_date
        , promotions.end_date as promotion_end_date
        , promotions.target_segment
        , promotions.minimum_order_value
        , promotions.new_customers_only
        , customers.customer_created_at
        , customers.customer_country_code
        , customers.is_subscriber
        , customers.subscription_start_date
        , assignment_order_rollup.potential_redeemed_order_count
        , assignment_order_rollup.potential_redeemed_order_count > 0 as has_potential_redeemed_order
        , assignment_order_rollup.first_potential_redeemed_order_timestamp
        , assignment_order_rollup.last_potential_redeemed_order_timestamp
        , assignment_order_rollup.potential_redeemed_discount_amount
        , assignment_order_rollup.potential_redeemed_final_amount
        , assignment_order_rollup.potential_redeemed_contribution_after_approved_refunds
    from assignments
    left join promotions
        on assignments.promotion_id = promotions.promotion_id
    left join customers
        on assignments.customer_id = customers.customer_id
    left join assignment_order_rollup
        on assignments.assignment_id = assignment_order_rollup.assignment_id

)

select *
from assignment_engagement
