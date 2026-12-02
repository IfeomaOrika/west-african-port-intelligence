-- West African port competitiveness index (dbt mirror of warehouse/build_duckdb.py).
-- Sub-indices are min-max normalised 0-100 across the West African set; the
-- composite reweights over whichever dimensions each port has data for.
-- Weights: scale .25, growth .20, infrastructure .20, cost .20, efficiency .15.
with ports as (
    select * from {{ ref('stg_ports') }}
    where port_id in ('LOME','TEMA','ABIDJAN','DAKAR','LAGOS','LEKKI','COTONOU')
),
latest_tp as (
    select port_id, teu as teu_latest
    from {{ ref('stg_throughput') }}
    qualify row_number() over (partition by port_id order by year desc) = 1
),
cagr as (
    select port_id,
           pow(max(teu)*1.0 / nullif(min(teu),0), 1.0/nullif(max(year)-min(year),0)) - 1 as teu_cagr
    from {{ ref('stg_throughput') }}
    group by port_id
),
berth as (
    select port_id, (value_low+value_high)/2.0 as berth_cost
    from {{ ref('port_charges') }}
    where charge_type = 'vessel_berthing'
),
dwell as (
    select port_id, (value_low+value_high)/2.0 as cargo_dwell
    from {{ ref('port_efficiency') }}
    where metric = 'cargo_dwell'
),
cppi as (
    select port_id, cppi_score
    from {{ ref('cppi_scores') }}
    where cppi_score is not null
    qualify row_number() over (partition by port_id order by year desc) = 1
),
base as (
    select p.port_id, p.port_name, p.country, p.max_draft_m,
           t.teu_latest, c.teu_cagr, b.berth_cost, d.cargo_dwell, s.cppi_score
    from ports p
    left join latest_tp t using (port_id)
    left join cagr c using (port_id)
    left join berth b using (port_id)
    left join dwell d using (port_id)
    left join cppi s using (port_id)
),
norm as (
    select *,
        100.0*(log10(teu_latest) - min(log10(teu_latest)) over()) / nullif(max(log10(teu_latest)) over() - min(log10(teu_latest)) over(),0) as scale,
        100.0*(teu_cagr - min(teu_cagr) over()) / nullif(max(teu_cagr) over() - min(teu_cagr) over(),0) as growth,
        100.0*(max_draft_m - min(max_draft_m) over()) / nullif(max(max_draft_m) over() - min(max_draft_m) over(),0) as infrastructure,
        100.0*(-berth_cost - min(-berth_cost) over()) / nullif(max(-berth_cost) over() - min(-berth_cost) over(),0) as cost,
        100.0*(-cargo_dwell - min(-cargo_dwell) over()) / nullif(max(-cargo_dwell) over() - min(-cargo_dwell) over(),0) as dwell_norm,
        100.0*(cppi_score - min(cppi_score) over()) / nullif(max(cppi_score) over() - min(cppi_score) over(),0) as cppi_norm
    from base
),
scored as (
    select *,
        coalesce((dwell_norm + cppi_norm)/2.0, dwell_norm, cppi_norm) as efficiency
    from norm
)
select
    port_id, port_name, country,
    round(scale,1) as scale, round(growth,1) as growth,
    round(infrastructure,1) as infrastructure, round(cost,1) as cost,
    round(efficiency,1) as efficiency,
    round((
        coalesce(scale*0.25,0) + coalesce(growth*0.20,0) + coalesce(infrastructure*0.20,0)
        + coalesce(cost*0.20,0) + coalesce(efficiency*0.15,0)
    ) / (
        (case when scale is not null then 0.25 else 0 end)
      + (case when growth is not null then 0.20 else 0 end)
      + (case when infrastructure is not null then 0.20 else 0 end)
      + (case when cost is not null then 0.20 else 0 end)
      + (case when efficiency is not null then 0.15 else 0 end)
    ), 1) as competitiveness
from scored
order by competitiveness desc
