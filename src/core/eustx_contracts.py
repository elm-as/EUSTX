"""Immutable contracts and custom exceptions for EUSTX."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


class EustxDataError(ValueError):
    """Raised when an API answer or a raw file is malformed."""


class EustxBuildError(RuntimeError):
    """Raised when the dbt build fails."""


@dataclass(frozen=True)
class LoadResult:
    """Outcome of one landing run: files loaded now and files skipped as already present."""

    loaded: tuple[str, ...]
    skipped: tuple[str, ...]


@dataclass(frozen=True)
class ReportTables:
    """Mart tables read back for the report."""

    quality_df: pd.DataFrame
    flags_df: pd.DataFrame
    eu_df: pd.DataFrame
    coverage_df: pd.DataFrame
    gap_df: pd.DataFrame
    latest_df: pd.DataFrame
