select
    order_id
    , order_product_revenue
    , order_product_cost
    , order_discount_amount
    , order_delivery_fee
    , order_delivery_cost
    , approved_refund_amount
    , order_contribution_before_refunds
    , order_contribution_after_approved_refunds
from {{ ref('int_order_financials') }}
where
    order_line_item_count < 1
    or order_total_quantity < 1
    or order_product_revenue < 0
    or order_product_cost < 0
    or order_product_discount < 0
    or order_discount_amount < 0
    or approved_refund_amount < 0
    or abs(order_list_revenue - order_subtotal_amount) > 0.02
    or abs(
        order_contribution_before_refunds
        - (
            order_product_revenue
            - order_product_cost
            - order_discount_amount
            + order_delivery_fee
            - order_delivery_cost
        )
    ) > 0.02
    or abs(
        order_contribution_after_approved_refunds
        - (order_contribution_before_refunds - approved_refund_amount)
    ) > 0.02
    or (
        order_subtotal_amount = 0
        and order_discount_rate is not null
    )
    or (
        order_subtotal_amount <> 0
        and abs(order_discount_rate - cast(order_discount_amount / order_subtotal_amount as decimal(18, 6))) > 0.000001
    )
