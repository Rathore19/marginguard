with counts as (

    select
        (select count(*) from {{ ref('int_promotion_assignment_engagement') }}) as intermediate_rows
        , (select count(*) from {{ ref('stg_promotion_assignments') }}) as staging_rows

)

select *
from counts
where intermediate_rows <> staging_rows
