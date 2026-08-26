with counts as (

    select
        (select count(*) from {{ ref('int_order_item_profitability') }}) as intermediate_rows,
        (select count(*) from {{ ref('stg_order_items') }}) as staging_rows

)

select *
from counts
where intermediate_rows <> staging_rows
