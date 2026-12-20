-- Fails if the fact table holds a country and month twice.
select geo, period from {{ ref('fct_unemployment') }} group by all having count(*) > 1
