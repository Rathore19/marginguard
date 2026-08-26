select
    promotion_id
    , coupon_redemption_rate
    , promotion_discount_rate
    , average_order_value
    , gross_margin
    , promoted_order_return_status_rate
from {{ ref('fct_promotion_campaign_metrics') }}
where
    promotion_revenue < 0
    or promoted_order_product_cost < 0
    or promoted_order_discount_amount < 0
    or promoted_order_approved_refund_amount < 0
    or (
        assignment_count = 0
        and coupon_redemption_rate is not null
    )
    or (
        assignment_count <> 0
        and abs(coupon_redemption_rate - cast(redeemed_assignment_count / assignment_count as decimal(18, 6))) > 0.000001
    )
    or (
        promoted_order_list_revenue = 0
        and promotion_discount_rate is not null
    )
    or (
        promoted_order_list_revenue <> 0
        and abs(
            promotion_discount_rate
            - cast(promoted_order_discount_amount / promoted_order_list_revenue as decimal(18, 6))
        ) > 0.000001
    )
    or (
        promoted_order_count = 0
        and average_order_value is not null
    )
    or (
        promoted_order_count <> 0
        and abs(average_order_value - cast(promoted_order_final_amount / promoted_order_count as decimal(18, 2))) > 0.01
    )
    or (
        promoted_order_product_revenue = 0
        and gross_margin is not null
    )
    or (
        promoted_order_product_revenue <> 0
        and abs(gross_margin - cast(promoted_order_gross_profit / promoted_order_product_revenue as decimal(18, 6))) > 0.000001
    )
    or (
        promoted_order_count = 0
        and promoted_order_return_status_rate is not null
    )
    or (
        promoted_order_count <> 0
        and abs(
            promoted_order_return_status_rate
            - cast(promoted_order_with_refund_status_count / promoted_order_count as decimal(18, 6))
        ) > 0.000001
    )
