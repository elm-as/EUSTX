-- Typed observations from the most recent snapshot of each (unit, adjustment) query.
-- File names are une_rt_m_<UNIT>_<S_ADJ>_<YYYY-MM-DD>.json; THS_PER has an underscore, so the date is read from the end.
with files as (
    select
        source_file,
        strptime(regexp_extract(source_file, '(\d{4}-\d{2}-\d{2})\.json$', 1), '%Y-%m-%d')::date as extracted_on
    from {{ source('raw', 'load_manifest') }}
),
typed as (
    select
        o.geo,
        strptime(o."time", '%Y-%m')::date                as period,
        o.unit,
        o.s_adj                                          as adjustment,
        try_cast(o.obs_value as double)                  as obs_value,
        nullif(o.obs_status, '')                         as obs_status,
        o.dataset_updated,
        o.source_file,
        f.extracted_on,
        m.geo is not null                                as is_eu27_member
    from {{ source('raw', 'observations') }} o
    join files f using (source_file)
    left join {{ ref('eu27_members') }} m on m.geo = o.geo
)
select * from typed
qualify extracted_on = max(extracted_on) over (partition by unit, adjustment)
