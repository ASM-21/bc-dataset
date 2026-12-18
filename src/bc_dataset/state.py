"""Small committed state that the pipeline keeps between builds.

data/state/<region>/summary.json      game version, source commit, row counts
data/state/<region>/first_seen.csv    kind,id,first_seen_version
data/state/<region>/fingerprints.csv  table,key,sha (first 12 hex of a row hash)

The state holds no game values, only IDs, versions, counts and hashes. It lets
the next build check row-count swings and the share of changed rows, and keep
first_seen_version across builds.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any

from . import rawio, writers

FINGERPRINT_TABLES = {"units": ("unit_id",), "unit_form_stats": ("unit_id", "form"),
                      "enemy_stats": ("enemy_id",)}


# Left out of the fingerprint: build metadata, and rarity_label, which is a fixed function of
# rarity_code (D-81). Leaving it out keeps fingerprints saved before the column existed
# comparable, so adding it does not count every unit row as changed.
UNHASHED = ("region", "game_version", "first_seen_version", "rarity_label")


def row_hash(row: dict[str, Any]) -> str:
    body = {k: v for k, v in row.items() if k not in UNHASHED}
    text = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def load(state_dir: Path, region: str) -> dict[str, Any] | None:
    base = state_dir / region
    if not (base / "summary.json").is_file():
        return None
    summary = json.loads((base / "summary.json").read_text(encoding="utf-8"))
    first_seen: dict[tuple[str, int], str] = {}
    fp_path = base / "first_seen.csv"
    if fp_path.is_file():
        for row in csv.DictReader(fp_path.open(encoding="utf-8", newline="")):
            first_seen[(row["kind"], int(row["id"]))] = row["first_seen_version"]
    fingerprints: dict[str, dict[str, str]] = {}
    fg_path = base / "fingerprints.csv"
    if fg_path.is_file():
        for row in csv.DictReader(fg_path.open(encoding="utf-8", newline="")):
            fingerprints.setdefault(row["table"], {})[row["key"]] = row["sha"]
    return {"summary": summary, "first_seen": first_seen, "fingerprints": fingerprints}


def fingerprints(tables: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for table, keys in FINGERPRINT_TABLES.items():
        out[table] = {"/".join(str(r[k]) for k in keys): row_hash(r) for r in tables[table]}
    return out


def rows_without_name(tables: dict[str, list[dict[str, Any]]]) -> dict[str, int]:
    """How many units, enemies and stages have no row in `names` (docs/ACCURACY.md)."""
    names = tables.get("names", [])
    named = {
        "units": {r["unit_id"] for r in names if r["entity_type"] == "unit_form"},
        "enemies": {r["enemy_id"] for r in names if r["entity_type"] == "enemy"},
        "stages": {r["stage_id"] for r in names if r["entity_type"] == "stage"},
    }
    keys = {"units": "unit_id", "enemies": "enemy_id", "stages": "stage_id"}
    return {table: sum(1 for r in tables.get(table, []) if r[key] not in named[table])
            for table, key in keys.items()}


def save(state_dir: Path, region: str, game_version: str, source_commit: str,
         tables: dict[str, list[dict[str, Any]]],
         stage_option_rules: dict[str, Any] | None = None,
         forms_beyond_stat_file: list[dict[str, int]] | None = None) -> list[Path]:
    """Write the state for this build. Returns the files that changed."""
    base = state_dir / region
    changed = []
    summary = {"schema_version": "1.3.0", "region": region, "game_version": game_version,
               "source_commit": source_commit,
               "rows": {name: len(rows) for name, rows in sorted(tables.items())},
               "rows_without_name": rows_without_name(tables)}
    if stage_option_rules is not None:
        summary["stage_option_rules"] = stage_option_rules
    if forms_beyond_stat_file is not None:
        summary["forms_beyond_stat_file"] = forms_beyond_stat_file
    if writers.write_text_if_changed(base / "summary.json", writers.json_text(summary)):
        changed.append(base / "summary.json")
    seen = []
    for kind, table, key in (("unit", "units", "unit_id"), ("enemy", "enemies", "enemy_id")):
        for row in tables[table]:
            seen.append((kind, row[key], row["first_seen_version"]))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["kind", "id", "first_seen_version"])
    for kind, ident, ver in sorted(seen):
        w.writerow([kind, ident, ver])
    if writers.write_text_if_changed(base / "first_seen.csv", buf.getvalue()):
        changed.append(base / "first_seen.csv")
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["table", "key", "sha"])
    for table, rows in sorted(fingerprints(tables).items()):
        for key in sorted(rows, key=lambda k: [int(p) for p in k.split("/")]):
            w.writerow([table, key, rows[key]])
    if writers.write_text_if_changed(base / "fingerprints.csv", buf.getvalue()):
        changed.append(base / "fingerprints.csv")
    return changed


def merged_first_seen(previous: dict[str, Any] | None, version: str
                      ) -> dict[tuple[str, int], str]:
    """Earliest version per ID from the previous state; new IDs get this version later."""
    if previous is None:
        return {}
    out = {}
    for key, seen in previous["first_seen"].items():
        out[key] = min(seen, version, key=rawio.version_key)
    return out
