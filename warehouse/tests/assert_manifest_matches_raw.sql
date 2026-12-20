-- Fails if a landed file has a different row count in the raw table than in the manifest.
select m.source_file
from {{ source('raw', 'load_manifest') }} m
left join (select source_file, count(*) as n from {{ source('raw', 'observations') }} group by 1) r using (source_file)
where coalesce(r.n, -1) <> m.row_count
