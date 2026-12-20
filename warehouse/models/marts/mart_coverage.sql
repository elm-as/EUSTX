-- For each country and adjustment of the rate: span, gaps inside the span and lag behind the freshest country.
with spans as (
    select geo, adjustment, is_eu27_member,
           min(period) as first_period, max(period) as last_period, count(*) as months
    from {{ ref('stg_observations') }}
    where unit = 'PC_ACT'
    group by all
),
freshest as (select max(period) as latest from {{ ref('stg_observations') }})
select
    s.*,
    datediff('month', s.first_period, s.last_period) + 1 - s.months        as missing_inside_span,
    datediff('month', s.last_period, f.latest)                             as months_behind_freshest
from spans s cross join freshest f
order by adjustment, geo
