-- One row per country and month: rate and count for each adjustment side by side.
select
    geo,
    period,
    is_eu27_member,
    max(obs_value) filter (where unit = 'PC_ACT' and adjustment = 'SA')   as rate_sa,
    max(obs_value) filter (where unit = 'PC_ACT' and adjustment = 'TC')   as rate_tc,
    max(obs_value) filter (where unit = 'PC_ACT' and adjustment = 'NSA')  as rate_nsa,
    max(obs_value) filter (where unit = 'THS_PER' and adjustment = 'SA')  as unemployed_sa_k,
    max(obs_value) filter (where unit = 'THS_PER' and adjustment = 'NSA') as unemployed_nsa_k,
    max(obs_status) filter (where unit = 'PC_ACT' and adjustment = 'SA')  as status_rate_sa
from {{ ref('stg_observations') }}
group by all
