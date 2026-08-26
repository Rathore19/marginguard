with counts as (

    select
        (select count(*) from {{ ref('int_promotion_order_context') }}) as promotion_order_rows
        , (
            select count(*)
            from {{ ref('stg_orders') }}
            where promotion_id is not null
        ) as promoted_staging_order_rows

)

select *
from counts
where promotion_order_rows <> promoted_staging_order_rows
