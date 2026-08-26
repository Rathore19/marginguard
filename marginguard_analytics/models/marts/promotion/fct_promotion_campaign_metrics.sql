/*
Grain: one row per promotion_id.
Unique key: promotion_id.
This mart exposes the first promotion campaign metrics that can be computed
from approved or high-confidence existing intermediate measures. Ambiguous
metrics such as lift, incrementality, cannibalization, CAC, ROAS, retention, and
RPV are intentionally excluded until business definitions and required source
data are approved.
*/

with promotion_performance as (

    select
        promotion_id
        , promotion_name
        , promotion_type
        , discount_value
        , promotion_start_date
        , promotion_end_date
        , promotion_duration_days
        , target_segment
        , minimum_order_value
        , new_customers_only
        , assignment_count
        , assigned_customer_count
        , redeemed_assignment_count
        , assignment_redemption_rate
        , promoted_order_count
        , promoted_order_customer_count
        , non_cancelled_promoted_order_count
        , promoted_order_with_refund_status_count
        , promoted_order_list_revenue
        , promoted_order_product_revenue
        , promoted_order_product_cost
        , promoted_order_product_discount
        , promoted_order_gross_profit
        , promoted_order_discount_amount
        , promoted_order_delivery_fee
        , promoted_order_delivery_cost
        , promoted_order_delivery_contribution
        , promoted_order_final_amount
        , promoted_order_approved_refund_amount
        , promoted_order_contribution_before_refunds
        , promoted_order_contribution_after_approved_refunds
    from {{ ref('int_promotion_performance') }}

)

, campaign_metrics as (

    select
        promotion_id
        , promotion_name
        , promotion_type
        , discount_value
        , promotion_start_date
        , promotion_end_date
        , promotion_duration_days
        , target_segment
        , minimum_order_value
        , new_customers_only
        , assignment_count
        , assigned_customer_count
        , redeemed_assignment_count
        , assignment_redemption_rate as coupon_redemption_rate
        , promoted_order_count
        , promoted_order_customer_count
        , non_cancelled_promoted_order_count
        , promoted_order_with_refund_status_count
        , promoted_order_product_revenue as promotion_revenue
        , promoted_order_list_revenue
        , promoted_order_product_revenue
        , promoted_order_product_cost
        , promoted_order_product_discount
        , promoted_order_gross_profit
        , promoted_order_discount_amount
        , cast(
            case
                when promoted_order_list_revenue = 0 then null
                else promoted_order_discount_amount / promoted_order_list_revenue
            end
            as decimal(18, 6)
        ) as promotion_discount_rate
        , cast(
            case
                when promoted_order_count = 0 then null
                else promoted_order_final_amount / promoted_order_count
            end
            as decimal(18, 2)
        ) as average_order_value
        , cast(
            case
                when promoted_order_product_revenue = 0 then null
                else promoted_order_gross_profit / promoted_order_product_revenue
            end
            as decimal(18, 6)
        ) as gross_margin
        , cast(
            case
                when promoted_order_count = 0 then null
                else promoted_order_with_refund_status_count / promoted_order_count
            end
            as decimal(18, 6)
        ) as promoted_order_return_status_rate
        , promoted_order_delivery_fee
        , promoted_order_delivery_cost
        , promoted_order_delivery_contribution
        , promoted_order_final_amount
        , promoted_order_approved_refund_amount
        , promoted_order_contribution_before_refunds
        , promoted_order_contribution_after_approved_refunds
    from promotion_performance

)

select *
from campaign_metrics
