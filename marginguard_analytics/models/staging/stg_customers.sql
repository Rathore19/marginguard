with source as (

    select *
    from {{ source('raw', 'customers') }}

),

stg_customers as (

    select
        cast(customer_id as varchar) as customer_id,
        cast(created_at as timestamp) as created_at,
        cast(country as varchar) as country_code,
        cast(is_subscriber as boolean) as is_subscriber,
        cast(subscription_start_date as timestamp) as subscription_start_date

    from source

)

select *
from stg_customers