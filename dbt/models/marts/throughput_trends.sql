-- Year-on-year growth and CAGR per port, West African ports only.
with tp as (
    select * from {{ ref('stg_throughput') }}
),
ranked as (
    select
        port_id, year, teu,
        lag(teu)  over (partition by port_id order by year) as prev_teu,
        first_value(teu) over (partition by port_id order by year) as first_teu,
        first_value(year) over (partition by port_id order by year) as first_year
    from tp
)
select
    port_id,
    year,
    teu,
    round(100.0 * (teu - prev_teu) / nullif(prev_teu, 0), 1) as yoy_pct,
    case when year > first_year and first_teu > 0
         then round(100.0 * (pow(teu * 1.0 / first_teu, 1.0 / (year - first_year)) - 1), 1)
    end as cagr_pct_to_date
from ranked
order by port_id, year
