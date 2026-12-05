-- Data quality check: the seven retailer types should add up to the published total
-- (current prices, actual values) within 1% in every month where all seven are reported.
with f as (
    select * from {{ ref('fct_retail_sales_monthly') }}
),

parts as (
    select month_end, sum(sales_current_rm) as sum_of_types, count(*) as n_types
    from f
    where retailer_type_code <> 'TOTAL'
    group by 1
),

total as (
    select month_end, sales_current_rm as total
    from f
    where retailer_type_code = 'TOTAL'
)

select p.month_end, p.sum_of_types, t.total,
       round(100.0 * abs(p.sum_of_types - t.total) / t.total, 2) as difference_pct
from parts p
join total t using (month_end)
where p.n_types = 7
  and abs(p.sum_of_types - t.total) / t.total > 0.01
