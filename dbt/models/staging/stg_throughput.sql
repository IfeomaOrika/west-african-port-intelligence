with source as (
    select * from {{ ref('throughput_teu') }}
)
select
    port_id,
    cast(year as integer)  as year,
    cast(teu as bigint)     as teu,
    confidence,
    source_id,
    notes
from source
