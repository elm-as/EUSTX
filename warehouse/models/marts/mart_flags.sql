-- Status flags on the seasonally adjusted rate: b = break in series, d = definition differs.
select
    obs_status,
    count(*)                                                    as observations,
    count(distinct geo)                                         as countries,
    string_agg(geo || ' ' || strftime(period, '%Y-%m'), ', ' order by period) as where_and_when
from {{ ref('stg_observations') }}
where unit = 'PC_ACT' and adjustment = 'SA' and obs_status is not null
group by all
order by observations desc
