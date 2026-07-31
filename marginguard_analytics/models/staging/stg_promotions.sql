with source as (

    select *
    from {{ source('raw', 'promotions') }}

),

stg_promotions as (

    select
        cast(promotion_id as varchar) as promotion_id,
        cast(promotion_name as varchar) as promotion_name,
        cast(promotion_type as varchar) as promotion_type,
        cast(discount_value as decimal(10, 2)) as discount_value,
        cast(start_date as timestamp) as start_date,
        cast(end_date as timestamp) as end_date,
        cast(target_segment as varchar) as target_segment,
        cast(minimum_order_value as decimal(10, 2)) as minimum_order_value,
        cast(new_customers_only as boolean) as new_customers_only

    from source

)

select *
from stg_promotions
