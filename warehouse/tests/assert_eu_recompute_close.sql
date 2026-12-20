-- With all 27 members reporting, the rebuilt seasonally adjusted EU rate must stay within the tolerance
-- of the published one (the published rates have one decimal, so the implied labour forces are rounded).
select period, rate_gap_pp
from {{ ref('mart_eu_recompute') }}
where adjustment = 'SA' and members_reporting = 27 and abs(rate_gap_pp) > {{ var('recompute_tolerance_pp') }}
