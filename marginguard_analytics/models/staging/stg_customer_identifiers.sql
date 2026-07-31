with source as (

    select *
    from {{ source('raw', 'customer_identifiers') }}

),

stg_customer_identifiers as (

    select
        cast(identifier_id as varchar) as identifier_id,
        cast(customer_id as varchar) as customer_id,
        cast(identifier_type as varchar) as identifier_type,
        cast(identifier_value as varchar) as identifier_value,
        cast(first_seen_at as timestamp) as first_seen_at

    from source

)

select *
from stg_customer_identifiers
