-- Freshness check: Stats SA publishes with a lag of about 7 weeks, so the latest month
-- should never be more than 4 months old. Fails if the download silently stopped updating.
select max(month_end) as latest_month
from {{ ref('fct_retail_sales_monthly') }}
having max(month_end) < current_date - interval 4 month
