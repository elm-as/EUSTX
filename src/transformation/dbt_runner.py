"""Run `dbt build` (seeds, models, tests) on the DuckDB warehouse through dbt's Python API."""

from __future__ import annotations

import os
from pathlib import Path

from dbt.cli.main import dbtRunner

from src.core.eustx_contracts import EustxBuildError


def run_dbt_build(dbt_dir: Path, database_path: Path) -> int:
    """Build every seed, model and test; return the number of executed nodes or raise on failure."""
    os.environ["EUSTX_DUCKDB_PATH"] = str(database_path)
    result = dbtRunner().invoke(["build", "--project-dir", str(dbt_dir), "--profiles-dir", str(dbt_dir), "--quiet"])
    if not result.success:
        raise EustxBuildError(f"dbt build failed: {result.exception}")
    return len(result.result.results)
