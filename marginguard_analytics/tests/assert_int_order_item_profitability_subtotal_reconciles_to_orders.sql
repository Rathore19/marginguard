with item_subtotals as (

    select
        order_id,
        cast(sum(line_list_revenue) as decimal(18, 2)) as item_subtotal_amount
    from {{ ref('int_order_item_profitability') }}
    group by order_id

),

order_subtotals as (

    select
        order_id,
        subtotal_amount as order_subtotal_amount
    from {{ ref('stg_orders') }}

)

select
    item_subtotals.order_id,
    item_subtotals.item_subtotal_amount,
    order_subtotals.order_subtotal_amount
from item_subtotals
left join order_subtotals
    on item_subtotals.order_id = order_subtotals.order_id
where abs(item_subtotals.item_subtotal_amount - order_subtotals.order_subtotal_amount) > 0.02
