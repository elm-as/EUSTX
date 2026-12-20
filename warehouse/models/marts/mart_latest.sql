-- Latest seasonally adjusted rate per country and its change over twelve months.
with latest as (
    select geo, max(period) as period from {{ ref('fct_unemployment') }} where rate_sa is not null group by geo
)
select
    f.geo,
    f.is_eu27_member,
    f.period                                        as latest_period,
    f.rate_sa                                       as latest_rate,
    y.rate_sa                                       as rate_year_before,
    round(f.rate_sa - y.rate_sa, 1)                 as change_12m_pp
from latest l
join {{ ref('fct_unemployment') }} f using (geo, period)
left join {{ ref('fct_unemployment') }} y on y.geo = f.geo and y.period = f.period - interval 12 month
order by latest_rate desc
