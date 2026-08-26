/*
Grain: one row per order_id.
Unique key: order_id.
This model aggregates item-level product economics and refund events to the
order grain so promotion models can reuse order-level financial measures without
joining directly to order items.
*/

with orders as (

    select
        order_id
        , customer_id
        , order_timestamp
        , country_code
        , order_status
        , promotion_id as order_promotion_id
        , subtotal_amount as order_subtotal_amount
        , discount_amount as order_discount_amount
        , delivery_fee as order_delivery_fee
        , delivery_cost as order_delivery_cost
        , final_amount as order_final_amount
    from {{ ref('stg_orders') }}

)

, order_item_rollup as (

    select
        order_id
        , count(*) as order_line_item_count
        , sum(quantity) as order_total_quantity
        , cast(sum(quantity * unit_list_price) as decimal(18, 2)) as order_list_revenue
        , cast(sum(quantity * unit_selling_price) as decimal(18, 2)) as order_product_revenue
        , cast(sum(quantity * unit_cost) as decimal(18, 2)) as order_product_cost
        , cast(sum(quantity * (unit_list_price - unit_selling_price)) as decimal(18, 2)) as order_product_discount
        , cast(sum(quantity * (unit_selling_price - unit_cost)) as decimal(18, 2)) as order_gross_profit
    from {{ ref('stg_order_items') }}
    group by order_id

)

, refund_rollup as (

    select
        order_id
        , count(*) as refund_event_count
        , cast(sum(refund_amount) as decimal(18, 2)) as total_refund_amount
        , cast(
            sum(
                case
                    when refund_status = 'approved' then refund_amount
                    else 0
                end
            )
            as decimal(18, 2)
        ) as approved_refund_amount
        , sum(
            case
                when refund_status = 'approved' then 1
                else 0
            end
        ) as approved_refund_count
        , sum(
            case
                when refund_status = 'requested' then 1
                else 0
            end
        ) as requested_refund_count
        , sum(
            case
                when refund_status = 'rejected' then 1
                else 0
            end
        ) as rejected_refund_count
    from {{ ref('stg_refunds') }}
    group by order_id

)

, order_financials as (

    select
        orders.order_id
        , orders.customer_id
        , orders.order_timestamp
        , orders.country_code
        , orders.order_status
        , orders.order_promotion_id
        , orders.order_promotion_id is not null as has_promotion
        , orders.order_status <> 'cancelled' as is_non_cancelled_order
        , orders.order_status in ('partially_refunded', 'fully_refunded') as has_refund_status
        , order_item_rollup.order_line_item_count
        , order_item_rollup.order_total_quantity
        , order_item_rollup.order_list_revenue
        , order_item_rollup.order_product_revenue
        , order_item_rollup.order_product_cost
        , order_item_rollup.order_product_discount
        , order_item_rollup.order_gross_profit
        , orders.order_subtotal_amount
        , orders.order_discount_amount
        , cast(
            case
                when orders.order_subtotal_amount = 0 then null
                else orders.order_discount_amount / orders.order_subtotal_amount
            end
            as decimal(18, 6)
        ) as order_discount_rate
        , orders.order_delivery_fee
        , orders.order_delivery_cost
        , cast(orders.order_delivery_fee - orders.order_delivery_cost as decimal(18, 2)) as order_delivery_contribution
        , orders.order_final_amount
        , coalesce(refund_rollup.refund_event_count, 0) as refund_event_count
        , coalesce(refund_rollup.total_refund_amount, 0) as total_refund_amount
        , coalesce(refund_rollup.approved_refund_amount, 0) as approved_refund_amount
        , coalesce(refund_rollup.approved_refund_count, 0) as approved_refund_count
        , coalesce(refund_rollup.requested_refund_count, 0) as requested_refund_count
        , coalesce(refund_rollup.rejected_refund_count, 0) as rejected_refund_count
        , cast(
            order_item_rollup.order_product_revenue
            - order_item_rollup.order_product_cost
            - orders.order_discount_amount
            + orders.order_delivery_fee
            - orders.order_delivery_cost
            as decimal(18, 2)
        ) as order_contribution_before_refunds
        , cast(
            order_item_rollup.order_product_revenue
            - order_item_rollup.order_product_cost
            - orders.order_discount_amount
            + orders.order_delivery_fee
            - orders.order_delivery_cost
            - coalesce(refund_rollup.approved_refund_amount, 0)
            as decimal(18, 2)
        ) as order_contribution_after_approved_refunds
    from orders
    left join order_item_rollup
        on orders.order_id = order_item_rollup.order_id
    left join refund_rollup
        on orders.order_id = refund_rollup.order_id

)

select *
from order_financials
