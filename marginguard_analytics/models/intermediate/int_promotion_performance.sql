/*
Grain: one row per promotion_id.
Unique key: promotion_id.
This model summarizes reusable campaign-level assignment engagement and promoted
order economics. Assignment measures and order financial measures are aggregated
separately before joining to avoid multiplying money by assignment rows.
*/

with promotions as (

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

, assignment_summary as (

    select
        promotion_id
        , count(*) as assignment_count
        , count(distinct customer_id) as assigned_customer_count
        , sum(
            case
                when was_redeemed then 1
                else 0
            end
        ) as redeemed_assignment_count
        , sum(
            case
                when has_potential_redeemed_order then 1
                else 0
            end
        ) as assignment_with_potential_order_count
    from {{ ref('int_promotion_assignment_engagement') }}
    group by promotion_id

)

, order_summary as (

    select
        promotion_id
        , count(*) as promoted_order_count
        , count(distinct customer_id) as promoted_order_customer_count
        , sum(
            case
                when is_non_cancelled_order then 1
                else 0
            end
        ) as non_cancelled_promoted_order_count
        , sum(
            case
                when has_refund_status then 1
                else 0
            end
        ) as promoted_order_with_refund_status_count
        , cast(sum(order_list_revenue) as decimal(18, 2)) as promoted_order_list_revenue
        , cast(sum(order_product_revenue) as decimal(18, 2)) as promoted_order_product_revenue
        , cast(sum(order_product_cost) as decimal(18, 2)) as promoted_order_product_cost
        , cast(sum(order_product_discount) as decimal(18, 2)) as promoted_order_product_discount
        , cast(sum(order_gross_profit) as decimal(18, 2)) as promoted_order_gross_profit
        , cast(sum(order_discount_amount) as decimal(18, 2)) as promoted_order_discount_amount
        , cast(sum(order_delivery_fee) as decimal(18, 2)) as promoted_order_delivery_fee
        , cast(sum(order_delivery_cost) as decimal(18, 2)) as promoted_order_delivery_cost
        , cast(sum(order_delivery_contribution) as decimal(18, 2)) as promoted_order_delivery_contribution
        , cast(sum(order_final_amount) as decimal(18, 2)) as promoted_order_final_amount
        , cast(sum(approved_refund_amount) as decimal(18, 2)) as promoted_order_approved_refund_amount
        , cast(sum(order_contribution_before_refunds) as decimal(18, 2)) as promoted_order_contribution_before_refunds
        , cast(sum(order_contribution_after_approved_refunds) as decimal(18, 2)) as promoted_order_contribution_after_approved_refunds
    from {{ ref('int_promotion_order_context') }}
    group by promotion_id

)

, promotion_performance as (

    select
        promotions.promotion_id
        , promotions.promotion_name
        , promotions.promotion_type
        , promotions.discount_value
        , promotions.start_date as promotion_start_date
        , promotions.end_date as promotion_end_date
        , date_diff('day', cast(promotions.start_date as date), cast(promotions.end_date as date)) + 1 as promotion_duration_days
        , promotions.target_segment
        , promotions.minimum_order_value
        , promotions.new_customers_only
        , coalesce(assignment_summary.assignment_count, 0) as assignment_count
        , coalesce(assignment_summary.assigned_customer_count, 0) as assigned_customer_count
        , coalesce(assignment_summary.redeemed_assignment_count, 0) as redeemed_assignment_count
        , cast(
            case
                when coalesce(assignment_summary.assignment_count, 0) = 0 then null
                else assignment_summary.redeemed_assignment_count / assignment_summary.assignment_count
            end
            as decimal(18, 6)
        ) as assignment_redemption_rate
        , coalesce(assignment_summary.assignment_with_potential_order_count, 0) as assignment_with_potential_order_count
        , coalesce(order_summary.promoted_order_count, 0) as promoted_order_count
        , coalesce(order_summary.promoted_order_customer_count, 0) as promoted_order_customer_count
        , coalesce(order_summary.non_cancelled_promoted_order_count, 0) as non_cancelled_promoted_order_count
        , coalesce(order_summary.promoted_order_with_refund_status_count, 0) as promoted_order_with_refund_status_count
        , coalesce(order_summary.promoted_order_list_revenue, 0) as promoted_order_list_revenue
        , coalesce(order_summary.promoted_order_product_revenue, 0) as promoted_order_product_revenue
        , coalesce(order_summary.promoted_order_product_cost, 0) as promoted_order_product_cost
        , coalesce(order_summary.promoted_order_product_discount, 0) as promoted_order_product_discount
        , coalesce(order_summary.promoted_order_gross_profit, 0) as promoted_order_gross_profit
        , coalesce(order_summary.promoted_order_discount_amount, 0) as promoted_order_discount_amount
        , coalesce(order_summary.promoted_order_delivery_fee, 0) as promoted_order_delivery_fee
        , coalesce(order_summary.promoted_order_delivery_cost, 0) as promoted_order_delivery_cost
        , coalesce(order_summary.promoted_order_delivery_contribution, 0) as promoted_order_delivery_contribution
        , coalesce(order_summary.promoted_order_final_amount, 0) as promoted_order_final_amount
        , coalesce(order_summary.promoted_order_approved_refund_amount, 0) as promoted_order_approved_refund_amount
        , coalesce(order_summary.promoted_order_contribution_before_refunds, 0) as promoted_order_contribution_before_refunds
        , coalesce(order_summary.promoted_order_contribution_after_approved_refunds, 0) as promoted_order_contribution_after_approved_refunds
        , cast(
            case
                when coalesce(order_summary.promoted_order_count, 0) = 0 then null
                else order_summary.promoted_order_discount_amount / order_summary.promoted_order_count
            end
            as decimal(18, 2)
        ) as avg_discount_amount_per_promoted_order
        , cast(
            case
                when coalesce(order_summary.promoted_order_count, 0) = 0 then null
                else order_summary.promoted_order_contribution_after_approved_refunds / order_summary.promoted_order_count
            end
            as decimal(18, 2)
        ) as avg_contribution_after_approved_refunds_per_promoted_order
    from promotions
    left join assignment_summary
        on promotions.promotion_id = assignment_summary.promotion_id
    left join order_summary
        on promotions.promotion_id = order_summary.promotion_id

)

select *
from promotion_performance
