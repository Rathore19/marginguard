with mart_totals as (

    select
        count(*) as mart_rows
        , cast(sum(promotion_revenue) as decimal(18, 2)) as mart_promotion_revenue
        , cast(sum(promoted_order_discount_amount) as decimal(18, 2)) as mart_discount_amount
        , cast(sum(promoted_order_contribution_after_approved_refunds) as decimal(18, 2)) as mart_contribution_after_refunds
    from {{ ref('fct_promotion_campaign_metrics') }}

)

, intermediate_totals as (

    select
        count(*) as intermediate_rows
        , cast(sum(promoted_order_product_revenue) as decimal(18, 2)) as intermediate_promotion_revenue
        , cast(sum(promoted_order_discount_amount) as decimal(18, 2)) as intermediate_discount_amount
        , cast(sum(promoted_order_contribution_after_approved_refunds) as decimal(18, 2)) as intermediate_contribution_after_refunds
    from {{ ref('int_promotion_performance') }}

)

select
    mart_totals.mart_rows
    , intermediate_totals.intermediate_rows
    , mart_totals.mart_promotion_revenue
    , intermediate_totals.intermediate_promotion_revenue
    , mart_totals.mart_discount_amount
    , intermediate_totals.intermediate_discount_amount
    , mart_totals.mart_contribution_after_refunds
    , intermediate_totals.intermediate_contribution_after_refunds
from mart_totals
cross join intermediate_totals
where
    mart_totals.mart_rows <> intermediate_totals.intermediate_rows
    or abs(mart_totals.mart_promotion_revenue - intermediate_totals.intermediate_promotion_revenue) > 0.02
    or abs(mart_totals.mart_discount_amount - intermediate_totals.intermediate_discount_amount) > 0.02
    or abs(
        mart_totals.mart_contribution_after_refunds
        - intermediate_totals.intermediate_contribution_after_refunds
    ) > 0.02
