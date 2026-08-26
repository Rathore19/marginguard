with performance_totals as (

    select
        sum(assignment_count) as performance_assignment_count
        , sum(promoted_order_count) as performance_promoted_order_count
        , cast(sum(promoted_order_discount_amount) as decimal(18, 2)) as performance_promoted_discount_amount
        , cast(sum(promoted_order_contribution_after_approved_refunds) as decimal(18, 2)) as performance_promoted_contribution_after_refunds
    from {{ ref('int_promotion_performance') }}

)

, input_totals as (

    select
        (select count(*) from {{ ref('stg_promotion_assignments') }}) as input_assignment_count
        , (select count(*) from {{ ref('int_promotion_order_context') }}) as input_promoted_order_count
        , (
            select cast(sum(order_discount_amount) as decimal(18, 2))
            from {{ ref('int_promotion_order_context') }}
        ) as input_promoted_discount_amount
        , (
            select cast(sum(order_contribution_after_approved_refunds) as decimal(18, 2))
            from {{ ref('int_promotion_order_context') }}
        ) as input_promoted_contribution_after_refunds

)

select
    performance_totals.performance_assignment_count
    , input_totals.input_assignment_count
    , performance_totals.performance_promoted_order_count
    , input_totals.input_promoted_order_count
    , performance_totals.performance_promoted_discount_amount
    , input_totals.input_promoted_discount_amount
    , performance_totals.performance_promoted_contribution_after_refunds
    , input_totals.input_promoted_contribution_after_refunds
from performance_totals
cross join input_totals
where
    performance_totals.performance_assignment_count <> input_totals.input_assignment_count
    or performance_totals.performance_promoted_order_count <> input_totals.input_promoted_order_count
    or abs(performance_totals.performance_promoted_discount_amount - input_totals.input_promoted_discount_amount) > 0.02
    or abs(
        performance_totals.performance_promoted_contribution_after_refunds
        - input_totals.input_promoted_contribution_after_refunds
    ) > 0.02
