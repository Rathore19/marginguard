with source as (

    select *
    from {{ source('raw', 'refunds') }}

),

stg_refunds as (

    select
        cast(refund_id as varchar) as refund_id,
        cast(order_id as varchar) as order_id,
        cast(customer_id as varchar) as customer_id,
        cast(refund_timestamp as timestamp) as refund_timestamp,
        cast(refund_amount as decimal(10, 2)) as refund_amount,
        cast(refund_reason as varchar) as refund_reason,
        cast(refund_status as varchar) as refund_status

    from source

)

select *
from stg_refunds
