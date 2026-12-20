# EUSTX: Eurostat Monthly Unemployment, Extracted and Audited (DuckDB + dbt)

**Source:** Eurostat dissemination API, dataset `une_rt_m` (monthly unemployment by sex and age), all ages and both sexes, January 2000 to November 2026, 38 areas (EU27, euro area, member states, EFTA, candidates, US and Japan). Dataset updated 18 December 2026.
**Pipeline:** API extraction in JSON-stat → idempotent landing in DuckDB with a hash manifest → dbt staging, fact and marts with data tests → self-contained HTML report.
**Question:** can the headline EU27 figure be rebuilt from the member states, and what does the series hide (gaps, flags, adjustment methods)?

![EU27 rebuilt](images/eustx_eu_recompute.png)

## Key numbers

| | Value |
|---|---|
| Observations extracted (2 units × 3 adjustments) | 67,028 |
| EU27 rate rebuilt from the 27 members, seasonally adjusted, mean gap | **0.028 pp** (max 0.075) over 320 months |
| Months where the EU27 figure includes a member that has not reported | 2 (2000-01 without Estonia, 2026-10 without Malta) |
| Countries whose "seasonally adjusted" series equals their trend | **3** (DE, NL, IS) |
| Flags on the seasonally adjusted rate | 24 breaks in series, 14 "definition differs" |
| Month missing inside a series | US 2025-10 |
| EU27 latest | 6.2 % in October 2026 (6.0 % a year earlier) |

## Findings

**1. The EU27 rate adds up.** Each country's labour force is implied as unemployed / rate × 100; the EU rate rebuilt as total unemployed over total labour force matches the published one within 0.075 pp in all 320 months where the 27 members report, and the sum of members' unemployed matches the published EU count within 5,000. The small gaps come from rates published with one decimal. A dbt test (`assert_eu_recompute_close`) fails the build if the gap ever exceeds 0.1 pp.

**2. The EU figure is published before every member reports.** In October 2026 Malta has not reported yet, but the EU27 figure exists: its count is 11,000 above the sum of the 26 others, Malta's usual level. The same happens in January 2000 with Estonia (85,000). Eurostat fills the gap with an estimate; a user rebuilding the aggregate from country rows would get a different number.

**3. Only the seasonally adjusted series can be rebuilt.** Raw series are missing for Germany before 2007 and France before 2003, so the EU rebuild works for 237 months only. The trend-cycle series of Italy stops in 2003, which leaves 12 complete months.

**4. "Seasonally adjusted" does not mean the same thing everywhere.** For Germany, the Netherlands and Iceland the seasonally adjusted and trend series are identical in every month: these countries publish a trend as their adjusted figure. Elsewhere the two differ by 0.02 to 0.27 pp on average, up to 8.2 pp for North Macedonia in April 2013. Comparing monthly changes across countries mixes two smoothing levels.

**5. Coverage is uneven at the edge.** Ireland, the Netherlands and Sweden already have November 2026; Malta, Switzerland, Türkiye and Bosnia and Herzegovina stop at September. The United Kingdom ends in September 2020. The US series misses October 2025 (the month of the federal shutdown).

| SA versus trend | Latest month |
|---|---|
| ![SA vs TC](images/eustx_sa_tc_gap.png) | ![Latest](images/eustx_latest_rates.png) |

## Pipeline

```
Eurostat API (JSON-stat)  →  data/raw/une_rt_m_<UNIT>_<S_ADJ>_<date>.json     one file per query and extraction day
                          →  raw.observations + raw.load_manifest (SHA-256)  landing is idempotent; a changed file is refused
                          →  staging.stg_observations                         typed, latest snapshot per query, EU27 flag from a seed
                          →  marts.fct_unemployment                           one row per country and month
                          →  marts.mart_eu_recompute, mart_coverage, mart_sa_tc_gap, mart_flags, mart_latest, mart_extraction_quality
                          →  reports/eustx_unemployment_report.html           figures embedded
```

- **Extraction:** six queries (rate and count × SA, TC, NSA), each checked for the JSON-stat keys and for the requested unit, written through a `.partial` file.
- **Landing:** JSON-stat cells are flattened to rows (dimension codes, value, status flag, dataset update time), kept as text, tagged with the file name.
- **dbt:** 19 nodes, including `assert_manifest_matches_raw`, `assert_one_row_per_country_month`, `assert_eu_recompute_close`, accepted values on status flags and uniqueness tests.

## Run

```powershell
.\run.ps1                       # extracts today's snapshot (once a day), lands it, builds dbt, writes the report
python -m pytest -q             # 10 tests, including ELMAS compliance
```

Data: Eurostat, reused under CC BY 4.0. Raw files are downloaded at run time and not versioned.

## Limits

- One extraction day so far: the pipeline keeps every daily snapshot, but revisions between releases are not analysed yet.
- Only all ages and both sexes; youth unemployment has many more flags and gaps.
- The implied labour force inherits the rounding of the published rate; exact labour force figures come from another dataset (`lfsq_agan`).

## Structure

```
src/core            configuration and contracts
src/ingestion       API extraction and JSON-stat landing
src/transformation  dbt runner
src/reporting       mart queries, figures, HTML report
warehouse/          dbt project: seed, staging, marts, tests
```
