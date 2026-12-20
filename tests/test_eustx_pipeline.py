"""Unit tests for EUSTX: query URLs, answer checks, JSON-stat flattening, idempotent landing and built marts."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import duckdb
import pytest

from src.core.eustx_contracts import EustxDataError
from src.ingestion import api_extractor
from src.ingestion.landing_loader import flatten_json_stat, land_json_files

ROOT = Path(__file__).resolve().parent.parent
DATABASE = ROOT / "data" / "eustx.duckdb"
PAYLOAD = {
    "id": ["unit", "geo", "time"], "size": [1, 2, 2], "updated": "2026-12-18T23:00:00+0100",
    "dimension": {"unit": {"category": {"index": {"PC_ACT": 0}}},
                  "geo": {"category": {"index": {"BE": 0, "DE": 1}}},
                  "time": {"category": {"index": {"2026-09": 0, "2026-10": 1}}}},
    "value": {"0": 6.5, "1": 6.6, "3": 4.1}, "status": {"1": "b"},
}


def test_query_url_carries_every_filter() -> None:
    url = api_extractor.build_query_url("THS_PER", "SA")
    for part in ("une_rt_m?", "unit=THS_PER", "s_adj=SA", "age=TOTAL", "sex=T", "freq=M", "sinceTimePeriod=2000-01"):
        assert part in url


def test_answer_without_the_requested_unit_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api_extractor, "_get_text", lambda url: json.dumps(PAYLOAD))
    with pytest.raises(EustxDataError):
        api_extractor.fetch_series("THS_PER", "SA")


def test_flatten_keeps_values_flags_and_skips_empty_cells() -> None:
    frame = flatten_json_stat(PAYLOAD)
    assert len(frame) == 3                                   # la cellule DE 2026-09 est vide
    row = frame[(frame["geo"] == "BE") & (frame["time"] == "2026-10")].iloc[0]
    assert row["obs_value"] == "6.6" and row["obs_status"] == "b"
    assert frame.loc[frame["geo"] == "DE", "time"].tolist() == ["2026-10"]


def test_extraction_writes_one_file_per_query_and_day(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    monkeypatch.setattr(api_extractor, "fetch_series", lambda unit, adj: calls.append((unit, adj)) or "{}")
    api_extractor.extract_snapshot(tmp_path, date(2026, 12, 20))
    files = api_extractor.extract_snapshot(tmp_path, date(2026, 12, 20))
    assert len(calls) == 6 and len(files) == 6 and not list(tmp_path.glob("*.partial"))


def test_landing_is_idempotent_and_refuses_changed_files(tmp_path: Path) -> None:
    path = tmp_path / "une_rt_m_PC_ACT_SA_2026-12-20.json"
    path.write_text(json.dumps(PAYLOAD), encoding="utf-8")
    database = tmp_path / "w.duckdb"
    assert land_json_files(database, [path]).loaded == (path.name,)
    assert land_json_files(database, [path]).skipped == (path.name,)
    with duckdb.connect(str(database)) as connection:
        assert connection.execute("select count(*) from raw.observations").fetchone()[0] == 3
    path.write_text(json.dumps({**PAYLOAD, "value": {"0": 9.9}}), encoding="utf-8")
    with pytest.raises(EustxDataError):
        land_json_files(database, [path])


@pytest.mark.skipif(not DATABASE.exists(), reason="warehouse not built (run main.py)")
def test_built_marts() -> None:
    with duckdb.connect(str(DATABASE), read_only=True) as connection:
        members = connection.execute("select max(members_reporting) from marts.mart_eu_recompute").fetchone()[0]
        countries = connection.execute("select count(*) from marts.mart_latest").fetchone()[0]
    assert members == 27 and countries >= 35
