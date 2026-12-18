"""Sanity gates for a build. Any failure means: publish nothing, keep the last good output.

Gates (each failure carries a stable key for tools/gh_issue.py):
  schema        every JSON table validates against its schema
  formats       CSV, Parquet and JSON hold the same rows
  registry      every column of a clean table has a registry entry with a source,
                and no other column is present (no unmapped raw columns)
  keys          primary keys unique, foreign keys resolve (stage_restrictions to stages and
                unit_groups, unit_group_members to unit_groups and units, enemy_abilities
                to enemies), stage_maps and stage_families match the families in stages
  text          string columns hold only short single-line values (names, codes)
  rowcount      no table shrinks below 90% or grows past 150% of the previous build
  changed       at most 25% of the previous build's rows in units, unit_form_stats
                and enemy_stats change for the same key
  version       the game version does not go backwards for a region
  regions       regions on the same game version agree on shared keys, except the
                differences listed in registry/regional_differences.yml
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from . import rawio, state, writers
from .registry import Registry
from .schemagen import table_schema
from .tables import ALL_TABLE_NAMES, CLEAN_TABLES, column_order, dtypes, nullable_columns

ROWCOUNT_MIN = 0.90
ROWCOUNT_MAX = 1.50
CHANGED_MAX = 0.25
TEXT_COLUMNS = {"region", "game_version", "lang", "entity_type", "form_label", "ability",
                "first_seen_version", "name", "stage_id", "stage_family", "label_en", "label_ja",
                "list_type", "rarity_label"}
NAME_MAX_LEN = 120


@dataclass(frozen=True)
class Failure:
    key: str
    message: str


def load_build(region_dir: Path, registry: Registry) -> dict[str, list[dict[str, Any]]]:
    out = {}
    for name in ALL_TABLE_NAMES:
        payload = json.loads((region_dir / "json" / f"{name}.json").read_text(encoding="utf-8"))
        out[name] = payload["rows"]
    return out


def check_region(region_dir: Path, registry: Registry, previous: dict[str, Any] | None
                 ) -> list[Failure]:
    fails: list[Failure] = []
    region, version = region_dir.name.split("-", 1)
    tag = f"{region}"
    tables: dict[str, list[dict[str, Any]]] = {}
    for name in ALL_TABLE_NAMES:
        payload = json.loads((region_dir / "json" / f"{name}.json").read_text(encoding="utf-8"))
        validator = Draft202012Validator(table_schema(registry, name))
        errors = sorted(validator.iter_errors(payload), key=lambda e: list(e.absolute_path))
        for err in errors[:5]:
            path = "/".join(str(p) for p in err.absolute_path)
            fails.append(Failure(f"gate-schema-{tag}", f"{name}: {path}: {err.message}"))
        rows = payload["rows"]
        tables[name] = rows
        types = dtypes(registry, name)
        csv_path = region_dir / "csv" / f"{name}.csv"
        csv_rows = writers.read_csv(csv_path, types, nullable_columns(name))
        header = csv_path.read_text(encoding="utf-8").split("\n", 1)[0].split(",")
        if header != column_order(registry, name):
            fails.append(Failure(f"gate-registry-{tag}",
                                 f"{name}: CSV columns {header} != registry order"))
        pq_rows = writers.read_parquet(region_dir / "parquet" / f"{name}.parquet")
        if not (rows == csv_rows == pq_rows):
            fails.append(Failure(f"gate-formats-{tag}", f"{name}: CSV, Parquet and JSON differ"))
    fails += check_registry_coverage(tables, registry, tag)
    fails += check_keys(tables, tag)
    fails += check_text(tables, tag)
    if previous is not None:
        fails += check_against_previous(tables, previous, version, tag)
    return fails


def check_registry_coverage(tables: dict[str, list[dict]], registry: Registry,
                            tag: str) -> list[Failure]:
    fails = []
    for t in CLEAN_TABLES:
        expected = column_order(registry, t.name)
        for row in tables[t.name][:1]:
            if sorted(row) != sorted(expected):
                fails.append(Failure(f"gate-registry-{tag}",
                                     f"{t.name}: columns {sorted(row)} != registry {expected}"))
        for name in expected:
            col = registry.column(t.name, name)
            if not col.sources:
                fails.append(Failure(f"gate-registry-{tag}", f"{t.name}.{name} has no source"))
    return fails


def check_keys(tables: dict[str, list[dict]], tag: str) -> list[Failure]:
    fails = []
    index: dict[str, set[tuple]] = {}
    for t in CLEAN_TABLES:
        keys = [tuple(r[k] for k in t.primary_key) for r in tables[t.name]]
        if len(keys) != len(set(keys)):
            fails.append(Failure(f"gate-keys-{tag}", f"{t.name}: duplicate primary keys"))
        index[t.name] = set(keys)
    for t in CLEAN_TABLES:
        for cols, target, target_cols in t.foreign_keys:
            target_pk = next(x.primary_key for x in CLEAN_TABLES if x.name == target)
            if tuple(target_cols) != target_pk:
                raise ValueError(f"{t.name}: foreign key must use the {target} primary key")
            # A foreign key with an empty column (for example no unit group) points nowhere.
            missing = [r for r in tables[t.name]
                       if all(r[c] is not None for c in cols)
                       and tuple(r[c] for c in cols) not in index[target]]
            if missing:
                fails.append(Failure(f"gate-keys-{tag}",
                                     f"{t.name}: {len(missing)} rows point to no {target} row"))
    forms = {(r["region"], r["unit_id"], r["form"]) for r in tables["unit_forms"]}
    enemies = {(r["region"], r["enemy_id"]) for r in tables["enemies"]}
    stages = {(r["region"], r["stage_id"]) for r in tables["stages"]}
    for r in tables["names"]:
        if r["entity_type"] == "unit_form":
            ok = (r["region"], r["unit_id"], r["form"]) in forms
        elif r["entity_type"] == "stage":
            ok = (r["region"], r["stage_id"]) in stages
        else:
            ok = (r["region"], r["enemy_id"]) in enemies
        if not ok:
            fails.append(Failure(f"gate-keys-{tag}", f"names: {r} points to no row"))
            break
    stage_maps = {(r["region"], r["stage_family"], r["map_index"]) for r in tables["stages"]}
    stage_fams = {(r["region"], r["stage_family"]) for r in tables["stages"]}
    if any((r["region"], r["stage_family"], r["map_index"]) not in stage_maps
           for r in tables.get("stage_maps", [])):
        fails.append(Failure(f"gate-keys-{tag}", "stage_maps: a map with no stages row"))
    fams = {(r["region"], r["stage_family"]) for r in tables.get("stage_families", [])}
    if fams != stage_fams:
        fails.append(Failure(f"gate-keys-{tag}",
                             f"stage_families: families {sorted(fams ^ stage_fams)} are in only "
                             "one of stage_families and stages"))
    counts: dict[int, int] = {}
    for r in tables["unit_forms"]:
        counts[r["unit_id"]] = counts.get(r["unit_id"], 0) + 1
    for u in tables["units"]:
        if counts.get(u["unit_id"], 0) != u["form_count"]:
            fails.append(Failure(f"gate-keys-{tag}",
                                 f"units: unit {u['unit_id']} form_count != unit_forms rows"))
            break
    return fails


def check_text(tables: dict[str, list[dict]], tag: str) -> list[Failure]:
    fails = []
    for t in CLEAN_TABLES:
        for row in tables[t.name]:
            for key, value in row.items():
                if isinstance(value, str):
                    if key not in TEXT_COLUMNS:
                        fails.append(Failure(f"gate-text-{tag}", f"{t.name}.{key} holds text"))
                        return fails
                    if "\n" in value or len(value) > NAME_MAX_LEN:
                        fails.append(Failure(f"gate-text-{tag}",
                                             f"{t.name}.{key}: long or multi-line text"))
                        return fails
    return fails


def check_against_previous(tables: dict[str, list[dict]], previous: dict[str, Any],
                           version: str, tag: str) -> list[Failure]:
    fails = []
    prev_version = previous["summary"]["game_version"]
    if rawio.version_key(version) < rawio.version_key(prev_version):
        fails.append(Failure(f"gate-version-{tag}",
                             f"game version {version} is older than the last build {prev_version}"))
    for name, before in previous["summary"]["rows"].items():
        now = len(tables.get(name, []))
        if before and not (ROWCOUNT_MIN * before <= now <= ROWCOUNT_MAX * before):
            fails.append(Failure(f"gate-rowcount-{tag}",
                                 f"{name}: {now} rows, previous build had {before}"))
    current = state.fingerprints(tables)
    for name, prev_rows in previous["fingerprints"].items():
        shared = [k for k in prev_rows if k in current.get(name, {})]
        if not shared:
            continue
        changed = sum(1 for k in shared if prev_rows[k] != current[name][k])
        if changed / len(shared) > CHANGED_MAX:
            fails.append(Failure(f"gate-changed-{tag}",
                                 f"{name}: {changed} of {len(shared)} rows changed"))
    return fails


def regional_differences(path: Path) -> set[tuple[str, str, str, str]]:
    """(table, key, column, region pair) entries that are allowed to differ."""
    if not path.is_file():
        return set()
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out = set()
    for item in data.get("differences", []):
        pair = "/".join(sorted(item["regions"]))
        for column in item["columns"]:
            out.add((item["table"], str(item["key"]), column, pair))
    return out


REGION_TABLES = {"units": ("unit_id",), "unit_forms": ("unit_id", "form"),
                 "unit_form_stats": ("unit_id", "form"), "enemies": ("enemy_id",),
                 "enemy_stats": ("enemy_id",), "stages": ("stage_id",),
                 "stage_spawns": ("stage_id", "line_index"),
                 "stage_families": ("stage_family",), "stage_maps": ("stage_family", "map_index"),
                 "stage_restrictions": ("stage_id", "rule_index"),
                 "unit_groups": ("unit_group_id",),
                 "unit_group_members": ("unit_group_id", "unit_id"),
                 "enemy_abilities": ("enemy_id", "ability")}


def region_diffs(a: dict[str, list[dict]], b: dict[str, list[dict]]
                 ) -> list[tuple[str, str, str]]:
    """(table, key, column) for every disagreement between two same-version builds.

    A key present in one region only is reported with column "(row)".
    """
    out = []
    for table, keys in REGION_TABLES.items():
        ia = {"/".join(str(r[k]) for k in keys): r for r in a[table]}
        ib = {"/".join(str(r[k]) for k in keys): r for r in b[table]}
        for key in sorted(set(ia) ^ set(ib)):
            out.append((table, key, "(row)"))
        for key in sorted(set(ia) & set(ib)):
            for col, value in ia[key].items():
                if col in ("region", "game_version", "first_seen_version"):
                    continue
                if ib[key][col] != value:
                    out.append((table, key, col))
    return out


def check_regions(builds: dict[str, tuple[str, dict[str, list[dict]]]], allowed_path: Path,
                  warnings: list[str] | None = None) -> list[Failure]:
    """builds: region -> (game_version, tables).

    If `warnings` is given, a listed difference that does not occur between two regions that
    were compared is appended to it (D-70): it no longer protects anything, and it would let the
    same difference come back unnoticed. That is a warning, not a failure.
    """
    allowed = regional_differences(allowed_path)
    fails = []
    regions = sorted(builds)
    for i, ra in enumerate(regions):
        for rb in regions[i + 1:]:
            va, ta = builds[ra]
            vb, tb = builds[rb]
            if va != vb:
                continue
            pair = "/".join(sorted((ra, rb)))
            diffs = region_diffs(ta, tb)
            extra = [d for d in diffs if (d[0], d[1], d[2], pair) not in allowed]
            if warnings is not None:
                seen = {(d[0], d[1], d[2], pair) for d in diffs}
                for t, k, c, _pair in sorted(a for a in allowed if a[3] == pair and a not in seen):
                    warnings.append(f"{allowed_path.name}: {t}[{k}].{c} is allowed to differ "
                                    f"between {ra} and {rb} ({va}), but it does not; remove the "
                                    "entry if the files no longer have it")
            if extra:
                sample = ", ".join(f"{t}[{k}].{c}" for t, k, c in extra[:5])
                fails.append(Failure(f"gate-regions-{pair.replace('/', '-')}",
                                     f"{ra} and {rb} ({va}) differ in {len(extra)} undocumented "
                                     f"places, for example {sample}"))
    return fails
