select
    order_item_id,
    line_list_revenue,
    line_product_revenue,
    line_product_cost,
    line_product_discount,
    line_gross_profit,
    line_gross_margin_percentage
from {{ ref('int_order_item_profitability') }}
where
    line_list_revenue < 0
    or line_product_revenue < 0
    or line_product_cost < 0
    or line_product_discount < 0
    or abs(line_list_revenue - cast(quantity * unit_list_price as decimal(18, 2))) > 0.01
    or abs(line_product_revenue - cast(quantity * unit_selling_price as decimal(18, 2))) > 0.01
    or abs(line_product_cost - cast(quantity * unit_cost as decimal(18, 2))) > 0.01
    or abs(line_product_discount - cast(quantity * (unit_list_price - unit_selling_price) as decimal(18, 2))) > 0.01
    or abs(line_gross_profit - cast(quantity * (unit_selling_price - unit_cost) as decimal(18, 2))) > 0.01
    or (
        line_product_revenue = 0
        and line_gross_margin_percentage is not null
    )
    or (
        line_product_revenue <> 0
        and abs(
            line_gross_margin_percentage
            - cast(line_gross_profit / line_product_revenue as decimal(18, 6))
        ) > 0.000001
    )
