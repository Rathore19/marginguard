select
    order_item_id,
    count(*) as row_count
from {{ ref('int_order_item_profitability') }}
group by order_item_id
having count(*) <> 1
