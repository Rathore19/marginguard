/*
Grain: one row per order_item_id.
This model calculates item-level product gross profitability. Order-level
discounts, delivery economics, and refunds are retained only as order context.
*/

with order_items as (

    select
        order_item_id,
        order_id,
        product_id,
        quantity,
        unit_list_price,
        unit_selling_price,
        unit_cost
    from {{ ref('stg_order_items') }}

),

orders as (

    select
        order_id,
        customer_id,
        order_timestamp,
        country_code,
        order_status,
        promotion_id as order_promotion_id,
        subtotal_amount as order_subtotal_amount,
        discount_amount as order_discount_amount,
        delivery_fee as order_delivery_fee,
        delivery_cost as order_delivery_cost,
        final_amount as order_final_amount
    from {{ ref('stg_orders') }}

),

products as (

    select
        product_id,
        category,
        brand_type
    from {{ ref('stg_products') }}

),

item_profitability as (

    select
        order_items.order_item_id,
        order_items.order_id,
        orders.customer_id,
        order_items.product_id,
        orders.order_timestamp,
        orders.country_code,
        orders.order_status,
        orders.order_promotion_id,
        products.category,
        products.brand_type,
        order_items.quantity,
        order_items.unit_list_price,
        order_items.unit_selling_price,
        order_items.unit_cost,
        cast(order_items.quantity * order_items.unit_list_price as decimal(18, 2)) as line_list_revenue,
        cast(order_items.quantity * order_items.unit_selling_price as decimal(18, 2)) as line_product_revenue,
        cast(order_items.quantity * order_items.unit_cost as decimal(18, 2)) as line_product_cost,
        cast(
            order_items.quantity * (order_items.unit_list_price - order_items.unit_selling_price)
            as decimal(18, 2)
        ) as line_product_discount,
        cast(
            order_items.quantity * (order_items.unit_selling_price - order_items.unit_cost)
            as decimal(18, 2)
        ) as line_gross_profit,
        cast(
            case
                when order_items.quantity * order_items.unit_selling_price = 0 then null
                else
                    (order_items.quantity * (order_items.unit_selling_price - order_items.unit_cost))
                    / (order_items.quantity * order_items.unit_selling_price)
            end
            as decimal(18, 6)
        ) as line_gross_margin_percentage,
        orders.order_subtotal_amount,
        orders.order_discount_amount,
        orders.order_delivery_fee,
        orders.order_delivery_cost,
        orders.order_final_amount
    from order_items
    left join orders
        on order_items.order_id = orders.order_id
    left join products
        on order_items.product_id = products.product_id

)

select *
from item_profitability
