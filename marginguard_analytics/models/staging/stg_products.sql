with source as (

    select *
    from {{ source('raw', 'products') }}

),

stg_products as (

    select
        cast(product_id as varchar) as product_id,
        cast(product_name as varchar) as product_name,
        cast(category as varchar) as category,
        cast(brand_type as varchar) as brand_type,
        cast(unit_cost as decimal(10, 2)) as unit_cost,
        cast(list_price as decimal(10, 2)) as list_price

    from source

)

select *
from stg_products
