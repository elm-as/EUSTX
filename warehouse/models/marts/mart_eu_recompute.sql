-- Rebuild the EU27 rate from the member states, month by month and for each adjustment.
-- Labour force of a country = unemployed / rate * 100; the EU rate = sum of unemployed / sum of labour force.
with members as (
    select period, adjustment, geo,
           max(obs_value) filter (where unit = 'PC_ACT')  as rate,
           max(obs_value) filter (where unit = 'THS_PER') as unemployed_k
    from {{ ref('stg_observations') }}
    where is_eu27_member
    group by all
),
summed as (
    select period, adjustment,
           count(*) filter (where rate > 0 and unemployed_k is not null)      as members_reporting,
           sum(unemployed_k) filter (where rate > 0)                          as members_unemployed_k,
           sum(unemployed_k / rate * 100) filter (where rate > 0)             as members_labour_force_k
    from members
    group by all
),
published as (
    select period, adjustment,
           max(obs_value) filter (where unit = 'PC_ACT')  as published_rate,
           max(obs_value) filter (where unit = 'THS_PER') as published_unemployed_k
    from {{ ref('stg_observations') }}
    where geo = '{{ var("eu_aggregate") }}'
    group by all
)
select
    p.period,
    p.adjustment,
    s.members_reporting,
    p.published_rate,
    round(100 * s.members_unemployed_k / s.members_labour_force_k, 3)        as recomputed_rate,
    round(100 * s.members_unemployed_k / s.members_labour_force_k - p.published_rate, 3) as rate_gap_pp,
    p.published_unemployed_k,
    s.members_unemployed_k,
    p.published_unemployed_k - s.members_unemployed_k                       as unemployed_gap_k
from published p
left join summed s using (period, adjustment)
order by adjustment, period
