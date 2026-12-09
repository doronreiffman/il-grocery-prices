-- At each chain of one store type (the var store_types), the items table's weighed is W2 and W3 worked again from the
-- prices table's rows that count (int_counted_prices), GS1 codes alone, as src/shopper/items.py works them over the
-- store type's stores (_across.yml): a store marks the product when every row of its says weighed (a row that says
-- nothing, NULL, is no yes); the product is weighed when the stores marking it, doubled, are more than the stores
-- listing it, a store whose rows say nothing among them. Compared on the chain-days both tables have (the Mac's sync
-- brings every day's items tables and the named day's prices tables alone), and only the items rows with the flag, so
-- a table written before the column is not; in a chain-day both tables have, a product with no row that counts is not
-- weighed. One row an items row whose flag differs.
with one_store_type as (
    select chain
    from (values
        {%- for store_type, store_type_chain in var('store_types').items() %}
        ('{{ store_type }}', '{{ store_type_chain }}'){{ "," if not loop.last }}
        {%- endfor %}
    ) as store_types (store_type, chain)
    group by chain
    having count(*) = 1
),

store_marks as (
    select prices.chain, prices.day, prices.barcode, prices.store, bool_and(coalesce(prices.weighed, false)) as marks
    from {{ ref('int_counted_prices') }} as prices
    semi join one_store_type on one_store_type.chain = prices.chain
    where prices.gs1
    group by prices.chain, prices.day, prices.barcode, prices.store
),

worked as (
    select chain, day, barcode, 2 * count(*) filter (where marks) > count(*) as weighed
    from store_marks
    group by chain, day, barcode
),

items as (
    select item.chain, item.day, item.barcode, item.weighed
    from {{ ref('stg_items') }} as item
    semi join one_store_type on one_store_type.chain = item.chain
    semi join (select distinct chain, day from worked) as priced
        on priced.chain = item.chain
        and priced.day = item.day
    where item.weighed is not null
)

select
    items.chain,
    items.day,
    items.barcode,
    items.weighed,
    coalesce(worked.weighed, false) as worked_weighed
from items
left join worked
    on worked.chain = items.chain
    and worked.day = items.day
    and worked.barcode = items.barcode
where items.weighed is distinct from coalesce(worked.weighed, false)
