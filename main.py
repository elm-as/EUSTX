"""End-to-end CLI for EUSTX: Eurostat API extraction, idempotent landing, dbt build, audit report."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from src.core.eustx_config import EustxPipelineConfig
from src.ingestion.api_extractor import extract_snapshot
from src.ingestion.landing_loader import land_json_files
from src.reporting.html_report import write_html_report
from src.reporting.report_figures import render_report_figures
from src.reporting.report_queries import compute_headline_numbers, read_report_tables
from src.transformation.dbt_runner import run_dbt_build


def execute_eustx_pipeline(root_dir: Path) -> dict:
    """Run every stage and return a summary dictionary."""
    config = EustxPipelineConfig.create_default(root_dir)
    files = extract_snapshot(config.paths.raw_dir, datetime.now(timezone.utc).date())
    load = land_json_files(config.paths.database_path, files)
    nodes = run_dbt_build(config.paths.dbt_dir, config.paths.database_path)
    tables, missing = read_report_tables(config.paths.database_path)
    kpis = compute_headline_numbers(tables, missing)
    figures = render_report_figures(tables, (config.paths.images_dir, config.theme))
    report = write_html_report(tables, kpis, (figures, config.paths.report_path))
    return {"loaded": len(load.loaded), "skipped": len(load.skipped), "dbt_nodes": nodes, "kpis": kpis,
            "report": str(report.relative_to(config.paths.project_root))}


if __name__ == "__main__":
    print(json.dumps(execute_eustx_pipeline(Path(__file__).parent), indent=2, default=str))
