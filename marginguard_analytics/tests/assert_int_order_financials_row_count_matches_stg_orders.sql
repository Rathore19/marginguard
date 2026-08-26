with counts as (

    select
        (select count(*) from {{ ref('int_order_financials') }}) as intermediate_rows
        , (select count(*) from {{ ref('stg_orders') }}) as staging_rows

)

select *
from counts
where intermediate_rows <> staging_rows
