with source as (
    select * from {{ ref('ports') }}
)
select
    port_id,
    port_name,
    country,
    city,
    cast(latitude as double)         as latitude,
    cast(longitude as double)        as longitude,
    role,
    main_operators,
    cast(max_draft_m as double)      as max_draft_m,
    cast(design_capacity_teu as bigint) as design_capacity_teu,
    status,
    notes
from source
