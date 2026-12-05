-- Calendar-year totals for complete years, with real growth and festive-season dependence.
with f as (

    select * from {{ ref('fct_retail_sales_monthly') }}

),

annual as (

    select
        retailer_type_code,
        year(month_end)                                                as year,
        count(*)                                                       as months_reported,
        sum(sales_current_rm)                                          as sales_current_rm,
        sum(sales_constant_rm)                                         as sales_constant_rm,
        sum(case when month(month_end) = 12 then sales_current_rm end) as december_sales_current_rm
    from f
    group by 1, 2

)

select
    retailer_type_code,
    year,
    sales_current_rm,
    sales_constant_rm,
    round(100.0 * (sales_constant_rm / nullif(lag(sales_constant_rm) over w, 0) - 1), 2) as real_growth_pct,
    round(100.0 * (sales_current_rm / nullif(lag(sales_current_rm) over w, 0) - 1), 2)   as nominal_growth_pct,
    round(100.0 * december_sales_current_rm / nullif(sales_current_rm, 0), 2)            as december_share_pct
from annual
where months_reported = 12
window w as (partition by retailer_type_code order by year)
