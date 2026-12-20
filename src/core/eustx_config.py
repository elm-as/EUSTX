"""Frozen configuration: Eurostat API, extracted series, paths and report theme for EUSTX."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

API_ROOT: str = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
DATASET: str = "une_rt_m"
SINCE: str = "2000-01"
UNITS: tuple[str, ...] = ("PC_ACT", "THS_PER")       # taux (% de la population active) et chômeurs (milliers)
ADJUSTMENTS: tuple[str, ...] = ("SA", "TC", "NSA")   # corrigé des variations saisonnières, tendance, brut
FIXED_FILTERS: dict[str, str] = {"age": "TOTAL", "sex": "T", "freq": "M"}
RAW_SCHEMA: str = "raw"
MANIFEST_TABLE: str = "load_manifest"


@dataclass(frozen=True)
class EustxPathConfig:
    """Filesystem paths for raw JSON files, the DuckDB warehouse, the dbt project and outputs."""

    project_root: Path
    raw_dir: Path
    database_path: Path
    dbt_dir: Path
    images_dir: Path
    report_path: Path


@dataclass(frozen=True)
class PlotThemeConfig:
    """Report palette."""

    page_bg: str = "#F8FAFC"
    surface_bg: str = "#FFFFFF"
    navy: str = "#111827"
    amber: str = "#D97706"
    teal: str = "#0F766E"
    rose: str = "#BE123C"
    slate: str = "#64748B"
    dpi: int = 200


@dataclass(frozen=True)
class EustxPipelineConfig:
    """Master immutable configuration for EUSTX."""

    paths: EustxPathConfig
    theme: PlotThemeConfig

    @classmethod
    def create_default(cls, root_dir: Path) -> EustxPipelineConfig:
        """Build default frozen configuration anchored at project root."""
        root = root_dir.resolve()
        paths = EustxPathConfig(project_root=root, raw_dir=root / "data" / "raw",
                                database_path=root / "data" / "eustx.duckdb", dbt_dir=root / "warehouse",
                                images_dir=root / "images", report_path=root / "reports" / "eustx_unemployment_report.html")
        return cls(paths=paths, theme=PlotThemeConfig())
