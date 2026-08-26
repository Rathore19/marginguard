/*
Grain: one row per promoted order_id.
Unique key: order_id.
This model adds promotion configuration context to orders that have a promotion
recorded on the order header.
*/

with promoted_orders as (

    select
        order_id
        , customer_id
        , order_timestamp
        , country_code
        , order_status
        , order_promotion_id as promotion_id
        , is_non_cancelled_order
        , has_refund_status
        , order_line_item_count
        , order_total_quantity
        , order_list_revenue
        , order_product_revenue
        , order_product_cost
        , order_product_discount
        , order_gross_profit
        , order_subtotal_amount
        , order_discount_amount
        , order_discount_rate
        , order_delivery_fee
        , order_delivery_cost
        , order_delivery_contribution
        , order_final_amount
        , refund_event_count
        , total_refund_amount
        , approved_refund_amount
        , approved_refund_count
        , requested_refund_count
        , rejected_refund_count
        , order_contribution_before_refunds
        , order_contribution_after_approved_refunds
    from {{ ref('int_order_financials') }}
    where order_promotion_id is not null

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

, promotion_order_context as (

    select
        promoted_orders.order_id
        , promoted_orders.customer_id
        , promoted_orders.order_timestamp
        , promoted_orders.country_code
        , promoted_orders.order_status
        , promoted_orders.promotion_id
        , promotions.promotion_name
        , promotions.promotion_type
        , promotions.discount_value
        , promotions.start_date as promotion_start_date
        , promotions.end_date as promotion_end_date
        , date_diff('day', cast(promotions.start_date as date), cast(promotions.end_date as date)) + 1 as promotion_duration_days
        , promotions.target_segment
        , promotions.minimum_order_value
        , promotions.new_customers_only
        , cast(promoted_orders.order_timestamp as date)
            between cast(promotions.start_date as date) and cast(promotions.end_date as date)
            as order_in_promotion_window
        , promoted_orders.order_subtotal_amount >= promotions.minimum_order_value as order_meets_minimum_value
        , promotions.promotion_type = 'percentage_discount' as is_percentage_discount
        , promotions.promotion_type = 'fixed_discount' as is_fixed_discount
        , promotions.promotion_type = 'free_delivery' as is_free_delivery
        , promotions.promotion_type = 'product_discount' as is_product_discount
        , promoted_orders.is_non_cancelled_order
        , promoted_orders.has_refund_status
        , promoted_orders.order_line_item_count
        , promoted_orders.order_total_quantity
        , promoted_orders.order_list_revenue
        , promoted_orders.order_product_revenue
        , promoted_orders.order_product_cost
        , promoted_orders.order_product_discount
        , promoted_orders.order_gross_profit
        , promoted_orders.order_subtotal_amount
        , promoted_orders.order_discount_amount
        , promoted_orders.order_discount_rate
        , promoted_orders.order_delivery_fee
        , promoted_orders.order_delivery_cost
        , promoted_orders.order_delivery_contribution
        , promoted_orders.order_final_amount
        , promoted_orders.refund_event_count
        , promoted_orders.total_refund_amount
        , promoted_orders.approved_refund_amount
        , promoted_orders.approved_refund_count
        , promoted_orders.requested_refund_count
        , promoted_orders.rejected_refund_count
        , promoted_orders.order_contribution_before_refunds
        , promoted_orders.order_contribution_after_approved_refunds
    from promoted_orders
    left join promotions
        on promoted_orders.promotion_id = promotions.promotion_id

)

select *
from promotion_order_context
