select
    retailer_type_code,
    retailer_type,
    short_name,
    sort_order,
    retailer_type_code = 'TOTAL' as is_total
from {{ ref('retailer_types') }}
