"""Write one region's build to disk: CSV, Parquet and JSON per table, plus metadata.

Layout of build/<region>-<version>/:
  csv/<table>.csv  parquet/<table>.parquet  json/<table>.json
  PROVENANCE.json
Tables include the metadata tables _columns and _versions.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from . import __version__, writers
from .registry import Registry
from .tables import CLEAN_TABLES, SCHEMA_VERSION, column_order, dtypes

NON_AFFILIATION = ("Unofficial fan project. Not affiliated with or endorsed by PONOS Corp. "
                   "The Battle Cats, its names and its game data are the property of PONOS.")


@dataclass(frozen=True)
class SourceInfo:
    source_name: str
    source_repo: str
    source_commit: str
    source_folder: str
    retrieved_utc: str


def build_dir_name(region: str, version: str) -> str:
    return f"{region}-{version}"


def columns_rows(registry: Registry, header_cells: dict[tuple[str, str], int]
                 ) -> list[dict[str, Any]]:
    """The _columns table. header_cells (build.header_cells of the folder this build read) gives
    the real cell of every column with a raw_header, so that raw_index follows the file's own
    layout (D-69); a missing entry is an error, never a silent fallback to the registry."""
    rows = []
    for table in CLEAN_TABLES:
        for name in column_order(registry, table.name):
            c = registry.column(table.name, name)
            raw_index = c.raw_index
            if c.raw_header is not None:
                if (c.table, c.name) not in header_cells:
                    raise ValueError(f"no header cell for {c.table}.{c.name}; pass "
                                     "build.header_cells() of the folder this build read")
                raw_index = header_cells[(c.table, c.name)]
            rows.append({
                "table": c.table, "name": c.name, "raw_file": c.raw_file,
                "raw_index": raw_index, "raw_header": c.raw_header,
                "transform": c.transform, "dtype": c.dtype,
                "unit": c.unit, "meaning": c.meaning, "higher_is_better": c.higher_is_better,
                "status": c.status, "verification": c.verification,
                "independence_unproven": c.independence_unproven, "verification_shown": c.label,
                "source_paths": " ; ".join(s["path"] for s in c.sources),
            })
    return rows


def write_region(out_root: Path, registry: Registry, region: str, version: str,
                 tables: dict[str, list[dict[str, Any]]], source: SourceInfo,
                 header_cells: dict[tuple[str, str], int]) -> Path:
    out = out_root / build_dir_name(region, version)
    for sub in ("csv", "parquet", "json"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    version_rows = []
    all_tables = dict(tables)
    all_tables["_columns"] = columns_rows(registry, header_cells)
    for name in [t.name for t in CLEAN_TABLES] + ["_columns"]:
        sha = _write_table(out, registry, name, region, version, all_tables[name])
        version_rows.append(_version_row(region, version, name, len(all_tables[name]), sha, source))
    version_rows.sort(key=lambda r: r["table"])
    _write_table(out, registry, "_versions", region, version, version_rows)
    provenance = {
        "schema_version": SCHEMA_VERSION,
        "dataset": "bc-dataset",
        "dataset_repo": "https://github.com/ASM-21/bc-dataset",
        "builder_version": __version__,
        "region": region,
        "game_version": version,
        "source": asdict(source),
        "notice": NON_AFFILIATION,
        "credits": "Raw data: BCData by fieryhenry. Column meanings: Battle Cats Ultimate and "
                   "the nyanko crate. Consistency check (not a second source): battlecatsinfo.",
    }
    writers.write_text_if_changed(out / "PROVENANCE.json", writers.json_text(provenance))
    return out


def _version_row(region: str, version: str, table: str, rows: int, sha: str,
                 source: SourceInfo) -> dict[str, Any]:
    return {"region": region, "game_version": version, "table": table, "rows": rows,
            "csv_sha256": sha, "source_name": source.source_name,
            "source_repo": source.source_repo, "source_commit": source.source_commit,
            "source_folder": source.source_folder, "retrieved_utc": source.retrieved_utc,
            "builder_version": __version__, "schema_version": SCHEMA_VERSION}


def _write_table(out: Path, registry: Registry, name: str, region: str, version: str,
                 rows: list[dict[str, Any]]) -> str:
    columns = column_order(registry, name)
    types = dtypes(registry, name)
    csv_path = out / "csv" / f"{name}.csv"
    writers.write_text_if_changed(csv_path, writers.csv_text(columns, rows))
    writers.write_parquet(out / "parquet" / f"{name}.parquet",
                          writers.arrow_table(columns, types, rows))
    payload = {"schema_version": SCHEMA_VERSION, "table": name, "region": region,
               "game_version": version, "rows": rows}
    writers.write_text_if_changed(out / "json" / f"{name}.json", writers.json_text(payload))
    return writers.sha256_file(csv_path)
