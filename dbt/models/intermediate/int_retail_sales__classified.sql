-- Classify each series by retailer type, price basis and seasonal adjustment.
with staged as (

    select * from {{ ref('stg_statssa__retail_trade_sales') }}

)

select
    series_code,
    month_end,
    coalesce(regexp_extract(series_code, '(621C|6220|6231|6232|6233|6234|6239)', 1), '') as dealer_code,
    case when series_group = 'Total' then 'TOTAL'
         else regexp_extract(series_code, '(621C|6220|6231|6232|6233|6234|6239)', 1) end   as retailer_type_code,
    case when lower(price_basis_label) like '%constant%' then 'constant' else 'current' end  as price_basis,
    case when lower(adjustment_label) like 'seasonally%' then 'seasonally_adjusted'
         else 'actual' end                                                                   as adjustment,
    value_rm
from staged
