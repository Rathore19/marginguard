with source as (

    select *
    from {{ source('raw', 'orders') }}

),

stg_orders as (

    select
        cast(order_id as varchar) as order_id,
        cast(customer_id as varchar) as customer_id,
        cast(order_timestamp as timestamp) as order_timestamp,
        cast(country as varchar) as country_code,
        cast(order_status as varchar) as order_status,
        cast(promotion_id as varchar) as promotion_id,
        cast(subtotal_amount as decimal(10, 2)) as subtotal_amount,
        cast(discount_amount as decimal(10, 2)) as discount_amount,
        cast(delivery_fee as decimal(10, 2)) as delivery_fee,
        cast(delivery_cost as decimal(10, 2)) as delivery_cost,
        cast(final_amount as decimal(10, 2)) as final_amount

    from source

)

select *
from stg_orders
