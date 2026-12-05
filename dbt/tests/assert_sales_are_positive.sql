-- Sales can never be zero or negative.
select retailer_type_code, month_end, sales_current_rm
from {{ ref('fct_retail_sales_monthly') }}
where sales_current_rm <= 0 or sales_constant_rm <= 0
