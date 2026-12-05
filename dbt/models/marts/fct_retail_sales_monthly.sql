-- One row per retailer type per month, with current/constant and actual/seasonally adjusted
-- sales side by side, plus growth, price and share measures.
with classified as (

    select * from {{ ref('int_retail_sales__classified') }}

),

pivoted as (

    select
        retailer_type_code,
        month_end,
        max(case when price_basis = 'current'  and adjustment = 'actual'              then value_rm end) as sales_current_rm,
        max(case when price_basis = 'constant' and adjustment = 'actual'              then value_rm end) as sales_constant_rm,
        max(case when price_basis = 'current'  and adjustment = 'seasonally_adjusted' then value_rm end) as sales_current_sa_rm,
        max(case when price_basis = 'constant' and adjustment = 'seasonally_adjusted' then value_rm end) as sales_constant_sa_rm
    from classified
    group by 1, 2

),

with_prices as (

    select
        *,
        -- Implied price deflator: how much retail prices have moved relative to the constant-price base
        100.0 * sales_current_rm / nullif(sales_constant_rm, 0) as implied_price_index
    from pivoted

),

with_growth as (

    select
        p.*,
        lag(sales_constant_rm, 12)    over w as sales_constant_rm_year_ago,
        lag(sales_current_rm, 12)     over w as sales_current_rm_year_ago,
        lag(sales_constant_sa_rm, 1)  over w as sales_constant_sa_rm_prev_month,
        lag(implied_price_index, 12)  over w as implied_price_index_year_ago
    from with_prices p
    window w as (partition by retailer_type_code order by month_end)

),

totals as (

    select month_end, sales_current_rm as total_sales_current_rm
    from pivoted
    where retailer_type_code = 'TOTAL'

)

select
    g.retailer_type_code,
    g.month_end,
    g.sales_current_rm,
    g.sales_constant_rm,
    g.sales_current_sa_rm,
    g.sales_constant_sa_rm,
    round(g.implied_price_index, 2)                                                            as implied_price_index,
    round(100.0 * (g.sales_constant_rm / nullif(g.sales_constant_rm_year_ago, 0) - 1), 2)       as real_growth_yoy_pct,
    round(100.0 * (g.sales_current_rm / nullif(g.sales_current_rm_year_ago, 0) - 1), 2)         as nominal_growth_yoy_pct,
    round(100.0 * (g.sales_constant_sa_rm / nullif(g.sales_constant_sa_rm_prev_month, 0) - 1), 2) as real_growth_mom_sa_pct,
    round(100.0 * (g.implied_price_index / nullif(g.implied_price_index_year_ago, 0) - 1), 2)   as retail_price_inflation_pct,
    round(100.0 * g.sales_current_rm / nullif(t.total_sales_current_rm, 0), 2)                 as share_of_total_pct
from with_growth g
left join totals t using (month_end)
