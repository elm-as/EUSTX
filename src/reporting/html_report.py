"""Self-contained HTML report (figures embedded as base64) rendered with Jinja2."""

from __future__ import annotations

import base64
from pathlib import Path

import pandas as pd
from jinja2 import Template

from src.core.eustx_contracts import ReportTables

TEMPLATE = Template("""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Eurostat monthly unemployment, audited</title>
<style>
body{font-family:system-ui,sans-serif;background:#F8FAFC;color:#111827;max-width:1000px;margin:auto;padding:24px}
h1{font-size:22px} h2{font-size:17px;margin-top:32px} .kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.kpi{background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:12px} .kpi b{font-size:22px;display:block}
table{border-collapse:collapse;width:100%;background:#fff;font-size:13px} td,th{border:1px solid #E2E8F0;padding:6px;text-align:right}
th{background:#F1F5F9} td:first-child,th:first-child{text-align:left} img{width:100%;margin-top:8px} .note{color:#64748B;font-size:13px}
img.half{width:49%}
</style></head><body>
<h1>Eurostat monthly unemployment (une_rt_m), audited</h1>
<p class="note">Eurostat dissemination API, dataset une_rt_m, all ages, both sexes, since 2000. Dataset updated {{ k.dataset_updated }}. Built by the EUSTX pipeline (DuckDB + dbt). Source: Eurostat, CC BY 4.0.</p>
<div class="kpis">
<div class="kpi"><b>{{ "{:,}".format(k.observations) }}</b>observations in {{ k.queries }} queries, {{ k.geos }} areas</div>
<div class="kpi"><b>{{ k.eu_mean_abs_gap_pp }} pp</b>mean gap, EU27 rate rebuilt from members vs published</div>
<div class="kpi"><b>{{ k.sa_equals_tc | length }}</b>countries whose adjusted series is their trend ({{ k.sa_equals_tc | join(", ") }})</div>
<div class="kpi"><b>{{ k.eu_latest }}</b>EU27, seasonally adjusted</div>
</div>
<h2>1. Extraction</h2>{{ quality }}
<h2>2. Can the EU27 figure be rebuilt from the member states?</h2><img src="data:image/png;base64,{{ figures[0] }}">
<p class="note">With all 27 members present ({{ k.eu_months_full }} of {{ k.eu_months_total }} months), the rebuilt rate differs from the published one by {{ k.eu_mean_abs_gap_pp }} pp on average and {{ k.eu_max_abs_gap_pp }} pp at most: the labour force is implied from rates published with one decimal. Months with a member missing: {{ k.eu_partial_months | join("; ") }}. Raw and trend series allow the rebuild for only {{ k.nsa_full_months }} and {{ k.tc_full_months }} months.</p>
<h2>3. Seasonally adjusted versus trend</h2><img src="data:image/png;base64,{{ figures[1] }}" class="half"><img src="data:image/png;base64,{{ figures[2] }}" class="half">
<h2>4. Coverage</h2>{{ coverage }}
<p class="note">Months missing inside a series: {{ k.missing_inside_series | join(", ") or "none" }}.</p>
<h2>5. Status flags on the adjusted rate</h2>{{ flags }}
<h2>6. Latest month</h2>{{ latest }}
</body></html>""")


def _table_html(frame: pd.DataFrame) -> str:
    """Compact HTML table."""
    return frame.to_html(index=False, border=0, float_format=lambda v: f"{v:,.2f}")


def write_html_report(tables: ReportTables, kpis: dict, paths: tuple[list[Path], Path]) -> Path:
    """Render the report with embedded figures."""
    figure_paths, report_path = paths
    figures = [base64.b64encode(p.read_bytes()).decode("ascii") for p in figure_paths]
    coverage = tables.coverage_df[(tables.coverage_df["months_behind_freshest"] > 1) | (tables.coverage_df["missing_inside_span"] > 0)]
    html = TEMPLATE.render(k=type("K", (), kpis), figures=figures, quality=_table_html(tables.quality_df),
                           coverage=_table_html(coverage), flags=_table_html(tables.flags_df),
                           latest=_table_html(tables.latest_df))
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(html, encoding="utf-8")
    return report_path
