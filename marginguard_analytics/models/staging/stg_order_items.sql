with source as (

    select *
    from {{ source('raw', 'order_items') }}

),

stg_order_items as (

    select
        cast(order_item_id as varchar) as order_item_id,
        cast(order_id as varchar) as order_id,
        cast(product_id as varchar) as product_id,
        cast(quantity as integer) as quantity,
        cast(unit_list_price as decimal(10, 2)) as unit_list_price,
        cast(unit_selling_price as decimal(10, 2)) as unit_selling_price,
        cast(unit_cost as decimal(10, 2)) as unit_cost

    from source

)

select *
from stg_order_items
