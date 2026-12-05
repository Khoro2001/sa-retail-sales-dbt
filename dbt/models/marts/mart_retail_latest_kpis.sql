-- Headline KPIs for the latest month, per retailer type.
with f as (

    select * from {{ ref('fct_retail_sales_monthly') }}

),

latest as (

    select max(month_end) as month_end from f where retailer_type_code = 'TOTAL'

),

rolling as (

    -- 3-month rolling real growth smooths out month-to-month noise (e.g. Easter timing)
    select
        retailer_type_code,
        month_end,
        sum(sales_constant_rm) over (partition by retailer_type_code order by month_end
                                     rows between 2 preceding and current row) as constant_3m,
        sum(sales_constant_rm) over (partition by retailer_type_code order by month_end
                                     rows between 14 preceding and 12 preceding) as constant_3m_year_ago
    from f

),

ytd as (

    select
        f.retailer_type_code,
        sum(case when year(f.month_end) = year(l.month_end) then f.sales_constant_rm end)     as constant_ytd,
        sum(case when year(f.month_end) = year(l.month_end) - 1
                  and month(f.month_end) <= month(l.month_end) then f.sales_constant_rm end)  as constant_ytd_prior
    from f cross join latest l
    where f.month_end <= l.month_end
    group by 1

)

select
    f.retailer_type_code,
    f.month_end                                                                     as latest_month,
    f.sales_current_rm,
    f.real_growth_yoy_pct,
    f.real_growth_mom_sa_pct,
    f.retail_price_inflation_pct,
    f.share_of_total_pct,
    round(100.0 * (r.constant_3m / nullif(r.constant_3m_year_ago, 0) - 1), 2)       as real_growth_3m_yoy_pct,
    round(100.0 * (y.constant_ytd / nullif(y.constant_ytd_prior, 0) - 1), 2)         as real_growth_ytd_pct
from f
join latest l on f.month_end = l.month_end
join rolling r on r.retailer_type_code = f.retailer_type_code and r.month_end = f.month_end
join ytd y on y.retailer_type_code = f.retailer_type_code
