"""Read the dbt marts back from DuckDB and derive the headline numbers."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from src.core.eustx_contracts import ReportTables

MARTS = {"quality_df": "mart_extraction_quality", "flags_df": "mart_flags", "eu_df": "mart_eu_recompute",
         "coverage_df": "mart_coverage", "gap_df": "mart_sa_tc_gap", "latest_df": "mart_latest"}
MISSING_MONTHS_SQL = """
with months as (
    select geo, unnest(generate_series(min(period), max(period), interval 1 month))::date as period
    from marts.fct_unemployment where rate_sa is not null group by geo)
select m.geo, strftime(m.period, '%Y-%m') as missing_month
from months m left join marts.fct_unemployment f on f.geo = m.geo and f.period = m.period and f.rate_sa is not null
where f.geo is null order by 1, 2"""


def read_report_tables(database_path: Path) -> tuple[ReportTables, pd.DataFrame]:
    """Load every mart used by the report, plus the months missing inside each seasonally adjusted series."""
    with duckdb.connect(str(database_path)) as connection:
        frames = {key: connection.sql(f"select * from marts.{name}").df() for key, name in MARTS.items()}
        missing = connection.sql(MISSING_MONTHS_SQL).df()
    return ReportTables(**frames), missing


def compute_headline_numbers(tables: ReportTables, missing: pd.DataFrame) -> dict:
    """KPIs shown at the top of the report and in the README."""
    sa = tables.eu_df[tables.eu_df["adjustment"] == "SA"]
    full = sa[sa["members_reporting"] == 27]
    partial = sa[sa["members_reporting"] < 27]
    coverage = tables.coverage_df[tables.coverage_df["adjustment"] == "SA"]
    gap = tables.gap_df.set_index("geo")
    eu_latest = tables.latest_df.set_index("geo").loc["EU27_2020"]
    return {
        "observations": int(tables.quality_df["observations"].sum()), "queries": len(tables.quality_df),
        "geos": int(tables.quality_df["geos"].max()), "dataset_updated": str(tables.quality_df["dataset_updated"].iloc[0]),
        "flagged_sa": int(tables.flags_df["observations"].sum()),
        "breaks_sa": int(tables.flags_df.set_index("obs_status")["observations"].get("b", 0)),
        "eu_months_full": len(full), "eu_months_total": len(sa),
        "eu_mean_abs_gap_pp": round(float(full["rate_gap_pp"].abs().mean()), 3),
        "eu_max_abs_gap_pp": round(float(full["rate_gap_pp"].abs().max()), 3),
        "eu_mean_abs_count_gap_k": round(float(full["unemployed_gap_k"].abs().mean()), 2),
        "eu_partial_months": [f"{p:%Y-%m}: {int(n)} members, published count {g:+.0f} thousand above the sum"
                              for p, n, g in zip(partial["period"], partial["members_reporting"], partial["unemployed_gap_k"])],
        "nsa_full_months": int(((tables.eu_df["adjustment"] == "NSA") & (tables.eu_df["members_reporting"] == 27)).sum()),
        "tc_full_months": int(((tables.eu_df["adjustment"] == "TC") & (tables.eu_df["members_reporting"] == 27)).sum()),
        "sa_equals_tc": sorted(gap.index[gap["max_abs_gap_pp"] == 0].tolist()),
        "largest_sa_tc_gap": f"{gap['max_abs_gap_pp'].idxmax()} {gap['max_abs_gap_pp'].max():.1f} pp",
        "lagging_two_months": sorted(coverage.loc[coverage["months_behind_freshest"] == 2, "geo"].tolist()),
        "missing_inside_series": [f"{g} {m}" for g, m in zip(missing["geo"], missing["missing_month"])],
        "eu_latest": f"{eu_latest['latest_rate']:.1f} % in {eu_latest['latest_period']:%Y-%m}",
    }
