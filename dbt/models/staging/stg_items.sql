-- The items tables' rows, renamed (stg_items.yml). The day is the folder's. A table written before the column weighed
-- has none (q81): the source reads its files by name, so such a file's rows give it NULL, and the empty typed row set
-- below gives the column when no file in the folder holds it (docs/dbt-layer.md, section 1).
select
    chain,
    "column" as store_type,
    "date" as day,
    code as barcode,
    listed,
    low,
    high,
    listing,
    wide,
    on_promotion,
    next_start,
    promotions,
    weighed
from (
    select * from {{ source('tables', 'items') }}
    union all by name
    select null::boolean as weighed where false
) as items
