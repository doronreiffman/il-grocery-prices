-- The prices tables' rows, renamed (stg_prices.yml). The day is the folder's. A table written before the column weighed
-- has none (q81): the source reads its files by name, so such a file's rows give it NULL, and the empty typed row set
-- below gives the column when no file in the folder holds it (docs/dbt-layer.md, section 1).
select
    chain,
    "date" as day,
    store,
    sub_chain,
    code,
    code_norm as barcode,
    gs1,
    price,
    file,
    weighed
from (
    select * from {{ source('tables', 'prices') }}
    union all by name
    select null::boolean as weighed where false
) as prices
