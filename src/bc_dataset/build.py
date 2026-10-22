"""Build the clean tables for one region from one BCData version folder.

Input: a folder named <version><region> (for example 14.7.0en) holding
DataLocal/ and resLocal/, laid out as in the BCData repository. Output: a dict
of table name to a list of row dicts, in primary key order.

Every value comes through a registry entry (registry/columns.yml). Derived
columns (IDs, form_count, form_label, first_seen_version) follow the rules in
docs/ID_SCHEME.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import rawio
from .registry import Ability, Column, Registry
from .tables import CLEAN_TABLES, column_order

UNIT_FILE = "DataLocal/unitNNN.csv"
ENEMY_FILE = "DataLocal/t_unit.csv"
UNITBUY_FILE = "DataLocal/unitbuy.csv"
UNITLEVEL_FILE = "DataLocal/unitlevel.csv"
FORM_LABELS = ("normal", "evolved", "true", "ultra")
MAX_FORMS = 4

# unitbuy.csv indices read only for the form_count rule (docs/ID_SCHEME.md).
BUY_TRUE_FORM_ID = 23
BUY_ULTRA_FORM_ID = 24
BUY_TRUE_FORM_LEVEL = 25
BUY_ULTRA_FORM_LEVEL = 26
BUY_TRUE_FORM_OBTAIN_LEVEL = 20


class BuildError(Exception):
    pass


@dataclass(frozen=True)
class SourceFolder:
    path: Path
    region: str
    game_version: str

    @classmethod
    def from_path(cls, path: Path) -> SourceFolder:
        parsed = rawio.parse_folder_name(path.name)
        if parsed is None:
            raise BuildError(f"{path.name} is not a <version><region> folder name such as 14.7.0en")
        version, region = parsed
        return cls(path=path, region=region, game_version=version)


def _apply(column: Column, row: list[str]) -> Any:
    if column.raw_index is None:
        raise BuildError(f"{column.table}.{column.name} has no raw index")
    value = rawio.cell(row, column.raw_index)
    if column.transform == "raw":
        return value
    if column.transform == "x2":
        return value * 2
    if column.transform == "div4":
        return rawio.trunc_div4(value)
    if column.transform == "flag":
        if value not in (0, 1):
            raise BuildError(f"{column.table}.{column.name}: flag value {value} is not 0 or 1")
        return value == 1
    raise BuildError(f"{column.table}.{column.name}: unknown transform {column.transform}")


def _rule(rule: str, value: int) -> bool:
    if rule == "eq1":
        return value == 1
    if rule == "ne1":
        return value != 1
    if rule == "ne0":
        return value != 0
    if rule == "gt0":
        return value > 0
    raise BuildError(f"unknown rule {rule}")


def ability_rows(abilities: tuple[Ability, ...], row: list[str]) -> list[dict[str, Any]]:
    out = []
    for ab in abilities:
        present_value = rawio.cell(row, ab.present["raw_index"])
        if ab.present["rule"] == "ne0" and present_value not in (0, 1) and ab.kind == "flag":
            raise BuildError(f"ability {ab.ability}: value {present_value} is not 0 or 1")
        if not _rule(ab.present["rule"], present_value):
            continue
        if ab.when and not _rule(ab.when["rule"], rawio.cell(row, ab.when["raw_index"])):
            continue
        rec: dict[str, Any] = {"ability": ab.ability, "chance_pct": None, "duration_frames": None,
                               "level": None, "value_pct": None, "threshold_pct": None,
                               "distance_min": None, "distance_width": None}
        for pname, spec in ab.params.items():
            value = rawio.cell(row, spec["raw_index"])
            if spec.get("transform", "raw") == "div4":
                value = rawio.trunc_div4(value)
            rec[pname] = value
        out.append(rec)
    return out


def form_count(n_rows: int, buy: list[str], names: list[str | None]) -> int:
    """The form_count rule from docs/ID_SCHEME.md."""
    if n_rows <= 0:
        return 0
    if n_rows == 1:
        return 1
    count = 2

    def named(k: int) -> bool:
        return k < len(names) and names[k] is not None

    true_evidence = (rawio.cell(buy, BUY_TRUE_FORM_ID) != 0
                     or rawio.cell(buy, BUY_TRUE_FORM_LEVEL) != -1
                     or rawio.cell(buy, BUY_TRUE_FORM_OBTAIN_LEVEL) != -1)
    ultra_evidence = (rawio.cell(buy, BUY_ULTRA_FORM_ID) != 0
                      or rawio.cell(buy, BUY_ULTRA_FORM_LEVEL) != -1)
    if n_rows >= 3 and (true_evidence or named(2)):
        count = 3
        if n_rows >= 4 and (ultra_evidence or named(3)):
            count = 4
    return count


def build_region(folder: SourceFolder, registry: Registry,
                 first_seen: dict[tuple[str, int], str] | None = None) -> dict[str, list[dict]]:
    """Build every clean table for one region folder."""
    data_local = folder.path / "DataLocal"
    res_local = folder.path / "resLocal"
    if not data_local.is_dir():
        raise BuildError(f"{folder.path}: no DataLocal folder")
    region, version = folder.region, folder.game_version
    lang = rawio.REGION_LANG[region]
    first_seen = first_seen or {}
    base = {"region": region, "game_version": version}

    unit_paths = rawio.unit_files(data_local)
    buy_rows = rawio.data_rows(data_local / "unitbuy.csv")
    level_rows = rawio.data_rows(data_local / "unitlevel.csv")
    if len(buy_rows) < len(unit_paths) or len(level_rows) < len(unit_paths):
        raise BuildError(f"{folder.path.name}: unitbuy.csv or unitlevel.csv has fewer rows than "
                         f"there are unit files ({len(unit_paths)})")
    if unit_paths and list(unit_paths) != list(range(len(unit_paths))):
        raise BuildError(f"{folder.path.name}: unit file numbers are not contiguous from 001")

    stat_cols = registry.raw_columns("unit_form_stats", UNIT_FILE)
    buy_cols = registry.raw_columns("units", UNITBUY_FILE)
    level_cols = registry.raw_columns("units", UNITLEVEL_FILE)

    units, forms, stats, abilities, names = [], [], [], [], []
    for unit_id, path in unit_paths.items():
        rows = rawio.data_rows(path)[:MAX_FORMS]
        buy = buy_rows[unit_id]
        unit_names = rawio.form_names(res_local / f"Unit_Explanation{unit_id + 1}_{lang}.csv")
        count = form_count(len(rows), buy, unit_names)
        urow = dict(base, unit_id=unit_id, form_count=count,
                    first_seen_version=first_seen.get(("unit", unit_id), version))
        for col in buy_cols:
            urow[col.name] = _apply(col, buy)
        for col in level_cols:
            urow[col.name] = _apply(col, level_rows[unit_id])
        units.append(urow)
        for form in range(count):
            row = rows[form]
            forms.append(dict(base, unit_id=unit_id, form=form, form_label=FORM_LABELS[form]))
            srow = dict(base, unit_id=unit_id, form=form)
            for col in stat_cols:
                srow[col.name] = _apply(col, row)
            stats.append(srow)
            for rec in ability_rows(registry.abilities, row):
                abilities.append(dict(base, unit_id=unit_id, form=form, **rec))
            if form < len(unit_names) and unit_names[form] is not None:
                names.append(dict(base, lang=lang, entity_type="unit_form", unit_id=unit_id,
                                  form=form, enemy_id=None, name=unit_names[form]))

    enemy_rows = rawio.data_rows(data_local / "t_unit.csv", header_lines=2)
    enemy_stat_cols = registry.raw_columns("enemy_stats", ENEMY_FILE)
    enemy_trait_cols = registry.raw_columns("enemies", ENEMY_FILE)
    enemies, enemy_stats = [], []
    for enemy_id, row in enumerate(enemy_rows):
        erow = dict(base, enemy_id=enemy_id,
                    first_seen_version=first_seen.get(("enemy", enemy_id), version))
        for col in enemy_trait_cols:
            erow[col.name] = _apply(col, row)
        enemies.append(erow)
        srow = dict(base, enemy_id=enemy_id)
        for col in enemy_stat_cols:
            srow[col.name] = _apply(col, row)
        enemy_stats.append(srow)
    for enemy_id, name in enumerate(rawio.enemy_names(res_local / "Enemyname.tsv")):
        if enemy_id < len(enemy_rows) and name is not None:
            names.append(dict(base, lang=lang, entity_type="enemy", unit_id=None, form=None,
                              enemy_id=enemy_id, name=name))

    tables = {"units": units, "unit_forms": forms, "unit_form_stats": stats,
              "unit_form_abilities": abilities, "enemies": enemies, "enemy_stats": enemy_stats,
              "names": names}
    return {name: order_rows(registry, name, rows) for name, rows in tables.items()}


def _sort_value(value: Any) -> tuple[int, Any]:
    return (0, "") if value is None else (1, value)


def order_rows(registry: Registry, table: str, rows: list[dict]) -> list[dict]:
    """Rows with columns in table order, sorted by primary key."""
    order = column_order(registry, table)
    pk = next(t.primary_key for t in CLEAN_TABLES if t.name == table)
    shaped = []
    for row in rows:
        missing = set(order) - set(row)
        extra = set(row) - set(order)
        if missing or extra:
            raise BuildError(f"{table}: columns missing {sorted(missing)} or not in the registry "
                             f"{sorted(extra)}")
        shaped.append({k: row[k] for k in order})
    shaped.sort(key=lambda r: tuple(_sort_value(r[k]) for k in pk))
    return shaped
