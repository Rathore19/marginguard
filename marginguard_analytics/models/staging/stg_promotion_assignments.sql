with source as (

    select *
    from {{ source('raw', 'promotion_assignments') }}

),

stg_promotion_assignments as (

    select
        cast(assignment_id as varchar) as assignment_id,
        cast(promotion_id as varchar) as promotion_id,
        cast(customer_id as varchar) as customer_id,
        cast(assigned_at as timestamp) as assigned_at,
        cast(expires_at as timestamp) as expires_at,
        cast(was_redeemed as boolean) as was_redeemed

    from source

)

select *
from stg_promotion_assignments
