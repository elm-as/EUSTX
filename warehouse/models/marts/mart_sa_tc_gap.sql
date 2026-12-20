-- How far the seasonally adjusted rate strays from the trend-cycle rate, per country.
select
    geo,
    count(*)                                                    as months_compared,
    round(avg(abs(rate_sa - rate_tc)), 3)                       as mean_abs_gap_pp,
    round(max(abs(rate_sa - rate_tc)), 2)                       as max_abs_gap_pp,
    arg_max(period, abs(rate_sa - rate_tc))                     as month_of_max_gap
from {{ ref('fct_unemployment') }}
where rate_sa is not null and rate_tc is not null
group by geo
order by mean_abs_gap_pp desc
