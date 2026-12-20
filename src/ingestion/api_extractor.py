"""Extraction from the Eurostat dissemination API: one JSON-stat file per unit and adjustment, per extraction day."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

from src.core.eustx_config import ADJUSTMENTS, API_ROOT, DATASET, FIXED_FILTERS, SINCE, UNITS
from src.core.eustx_contracts import EustxDataError

REQUIRED_KEYS: frozenset[str] = frozenset({"id", "size", "dimension", "value", "updated"})


def build_query_url(unit: str, adjustment: str) -> str:
    """URL for every country of one unit and adjustment, monthly, all ages and both sexes, since 2000."""
    params = {"format": "JSON", "lang": "EN", "unit": unit, "s_adj": adjustment, "sinceTimePeriod": SINCE, **FIXED_FILTERS}
    return f"{API_ROOT}/{DATASET}?{urllib.parse.urlencode(params)}"


def _get_text(url: str) -> str:
    """GET one URL with up to three attempts."""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=120) as response:
                return response.read().decode("utf-8")
        except (TimeoutError, OSError):
            time.sleep(5 * (attempt + 1))
    raise EustxDataError(f"No answer from {url}")


def fetch_series(unit: str, adjustment: str) -> str:
    """JSON-stat text for one query, after checking its structure and that the filters were applied."""
    text = _get_text(build_query_url(unit, adjustment))
    payload = json.loads(text)
    if not REQUIRED_KEYS <= payload.keys():
        raise EustxDataError(f"Unexpected answer for {unit}/{adjustment}: {text[:200]}")
    if payload["dimension"]["unit"]["category"]["index"].keys() != {unit}:
        raise EustxDataError(f"Filter on unit {unit} not applied")
    return text


def _write_atomic(target: Path, text: str) -> Path:
    """Write via a .partial name so an interrupted run never leaves a truncated file."""
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".partial")
    partial.write_text(text, encoding="utf-8")
    partial.replace(target)
    return target


def extract_snapshot(raw_dir: Path, today: date) -> list[Path]:
    """Write today's file for each unit and adjustment if missing; return every raw file (older snapshots too)."""
    for unit in UNITS:
        for adjustment in ADJUSTMENTS:
            target = raw_dir / f"{DATASET}_{unit}_{adjustment}_{today.isoformat()}.json"
            if not target.exists():
                _write_atomic(target, fetch_series(unit, adjustment))
    return sorted(raw_dir.glob(f"{DATASET}_*.json"))
