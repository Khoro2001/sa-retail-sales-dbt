-- Unpivot Stats SA's wide layout (one column per month) into one row per series per month.
with source as (

    select * from {{ source('statssa', 'retail_trade_sales_wide') }}

),

unpivoted as (

    unpivot source
    on columns('^MO[0-9]{6}$')
    into name period_code value raw_value

)

select
    trim(H03)                                         as series_code,
    trim(H04)                                         as series_group,
    nullif(trim(H05), '')                             as retailer_type_name,
    trim(H15)                                         as price_basis_label,
    trim(H16)                                         as adjustment_label,
    trim(H17)                                         as unit,
    last_day(make_date(
        cast(substr(period_code, 5, 4) as integer),   -- MOmmyyyy -> year
        cast(substr(period_code, 3, 2) as integer),   --          -> month
        1))                                           as month_end,
    try_cast(raw_value as double)                     as value_rm
from unpivoted
where try_cast(raw_value as double) is not null
