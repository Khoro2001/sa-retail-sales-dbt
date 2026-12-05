with bounds as (
    select min(month_end) as first_month, max(month_end) as last_month
    from {{ ref('fct_retail_sales_monthly') }}
),

months as (
    select last_day(cast(m as date)) as month_end
    from bounds, range(date_trunc('month', first_month), last_month + interval 1 day, interval 1 month) as t(m)
)

select
    month_end,
    year(month_end)                          as year,
    'Q' || quarter(month_end)                as quarter,
    month(month_end)                         as month_number,
    strftime(month_end, '%b')                as month_name,
    strftime(month_end, '%b %Y')             as month_label,
    month(month_end) = 12                    as is_december,
    month(month_end) in (11, 12)             as is_festive_season
from months
