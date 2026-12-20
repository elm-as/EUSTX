"""Flatten JSON-stat files into rows and land them idempotently in DuckDB, tracked by a manifest of file hashes."""

from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path

import duckdb
import pandas as pd

from src.core.eustx_config import MANIFEST_TABLE, RAW_SCHEMA
from src.core.eustx_contracts import EustxDataError, LoadResult

RAW_TABLE: str = "observations"


def hash_file(path: Path) -> str:
    """SHA-256 of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def flatten_json_stat(payload: dict) -> pd.DataFrame:
    """One row per cell that has a value or a status; dimension codes, value and flag kept as text."""
    ids, sizes = payload["id"], payload["size"]
    codes = [sorted(payload["dimension"][d]["category"]["index"].items(), key=lambda kv: kv[1]) for d in ids]
    if [len(c) for c in codes] != sizes:
        raise EustxDataError("Dimension sizes do not match the category lists")
    values, status = payload["value"], payload.get("status", {})
    cells = sorted({int(k) for k in values} | {int(k) for k in status})
    combos = list(itertools.product(*[[code for code, _ in c] for c in codes]))
    frame = pd.DataFrame([combos[i] for i in cells], columns=ids)
    frame["obs_value"] = [None if values.get(str(i)) is None else str(values[str(i)]) for i in cells]
    frame["obs_status"] = [status.get(str(i)) for i in cells]
    frame["dataset_updated"] = payload["updated"]
    return frame.astype("string")


def _ensure_tables(connection: duckdb.DuckDBPyConnection) -> None:
    """Create the raw schema and the manifest."""
    connection.execute(f"create schema if not exists {RAW_SCHEMA}")
    connection.execute(f"""create table if not exists {RAW_SCHEMA}.{MANIFEST_TABLE} (
        source_file varchar primary key, sha256 varchar, row_count bigint, loaded_at timestamp)""")


def land_json_file(connection: duckdb.DuckDBPyConnection, path: Path) -> int:
    """Append one flattened file to raw.observations, tagged with its file name, and record it in the manifest."""
    incoming = flatten_json_stat(json.loads(path.read_text(encoding="utf-8"))).assign(source_file=path.name)
    connection.register("incoming", incoming)
    exists = connection.execute("select count(*) from information_schema.tables where table_schema = ? and table_name = ?",
                                [RAW_SCHEMA, RAW_TABLE]).fetchone()[0]
    connection.execute(f"insert into {RAW_SCHEMA}.{RAW_TABLE} by name select * from incoming" if exists
                       else f"create table {RAW_SCHEMA}.{RAW_TABLE} as select * from incoming")
    connection.unregister("incoming")
    connection.execute(f"insert into {RAW_SCHEMA}.{MANIFEST_TABLE} values (?, ?, ?, current_timestamp)",
                       [path.name, hash_file(path), len(incoming)])
    return len(incoming)


def land_json_files(database_path: Path, paths: list[Path]) -> LoadResult:
    """Land every file not already in the manifest; a changed hash for a known file is an error."""
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(database_path)) as connection:
        _ensure_tables(connection)
        known = dict(connection.execute(f"select source_file, sha256 from {RAW_SCHEMA}.{MANIFEST_TABLE}").fetchall())
        changed = [p.name for p in paths if p.name in known and known[p.name] != hash_file(p)]
        if changed:
            raise EustxDataError(f"Files changed since they were loaded: {changed}")
        new = [p for p in paths if p.name not in known]
        for path in new:
            land_json_file(connection, path)
    return LoadResult(loaded=tuple(p.name for p in new), skipped=tuple(p.name for p in paths if p.name in known))
