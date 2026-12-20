-- One row per landed query: what came back and when Eurostat last updated the dataset.
select
    unit,
    adjustment,
    any_value(source_file)                          as source_file,
    any_value(dataset_updated)                      as dataset_updated,
    count(*)                                        as observations,
    count(distinct geo)                             as geos,
    min(period)                                     as first_period,
    max(period)                                     as last_period,
    count(obs_status)                               as flagged
from {{ ref('stg_observations') }}
group by all
order by unit, adjustment
