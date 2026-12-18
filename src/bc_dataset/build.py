"""Build the clean tables for one region from one BCData version folder.

Input: a folder named <version><region> (for example 14.7.0en) holding
DataLocal/ and resLocal/, laid out as in the BCData repository. Output: a dict
of table name to a list of row dicts, in primary key order.

Every value comes through a registry entry (registry/columns.yml). Derived
columns (IDs, form_count, form_label, first_seen_version) follow the rules in
docs/ID_SCHEME.md.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import rawio
from .registry import Ability, Column, Registry, stage_families
from .tables import CLEAN_TABLES, ENEMY_ABILITY_PARAMS, column_order

UNIT_FILE = "DataLocal/unitNNN.csv"
ENEMY_FILE = "DataLocal/t_unit.csv"
UNITBUY_FILE = "DataLocal/unitbuy.csv"
UNITLEVEL_FILE = "DataLocal/unitlevel.csv"
STAGE_LINE_FILE = "DataLocal/stage<family><map>_<stage>.csv, line 2"
SPAWN_LINE_FILE = "DataLocal/stage<family><map>_<stage>.csv, spawn lines"
# Stage columns that need more than one raw cell; their raw indices still come from the
# registry, and the rules are in docs/ID_SCHEME.md.
STAGE_OPTION_FILE = "DataLocal/Stage_option.csv"
MAP_OPTION_FILE = "DataLocal/Map_option.csv"
CHARAGROUP_FILE = "DataLocal/Charagroup.csv"
MAP_NUMBER_FACTOR = 1000  # game map number = collection * 1000 + map (BCU MapColc.getMap)
MAX_STAR_LEVELS = 4
# Map_option.csv is read by its header row (rawio.map_option, D-63): the star cells moved by one
# in game version 15.1 (BCU b0eeed9), and an unknown header stops the build (audit 3, A3-M2).
GROUP_LIST_TYPES = {0: "allow", 2: "deny"}  # Charagroup.csv type; others are UNKNOWN (OQ-29)
STAGE_DERIVED = {"enemy_base_enemy_id"}
SPAWN_DERIVED = {"base_hp_trigger", "magnification_hp_pct", "magnification_atk_pct"}
DEFAULT_MAGNIFICATION = 100
FORM_LABELS = ("normal", "evolved", "true", "ultra")
MAX_FORMS = 4
# English label per rarity code (units.rarity_label, D-81): codes 0 to 3 are the same in both
# label sets of localizable.tsv; code 4 is picBook_Rarity4 and code 5 rarity_name_6.
RARITY_LABELS = {0: "Normal", 1: "Special", 2: "Rare", 3: "Super Rare", 4: "Uber Super Rare",
                 5: "Legend Rare"}

# unitbuy.csv indices read only for the form_count rule (docs/ID_SCHEME.md).
BUY_TRUE_FORM_ID = 23
BUY_ULTRA_FORM_ID = 24
BUY_TRUE_FORM_LEVEL = 25
BUY_ULTRA_FORM_LEVEL = 26
BUY_TRUE_FORM_OBTAIN_LEVEL = 20
# nyankoPictureBookData.csv, one row per unit: cell 2 is the number of forms (D-60).
PICTURE_BOOK_FILE = "nyankoPictureBookData.csv"
PICTURE_BOOK_FORMS = 2


class BuildError(Exception):
    pass


@contextmanager
def _naming(path: Path) -> Iterator[None]:
    """Add the raw file's name to a format error raised while reading it (audit m5)."""
    try:
        yield
    except rawio.RawFormatError as exc:
        if str(exc).startswith(path.name):
            raise
        raise rawio.RawFormatError(f"{path.name}: {exc}") from exc


@dataclass(frozen=True)
class SourceFolder:
    path: Path
    region: str
    game_version: str

    @classmethod
    def from_path(cls, path: Path, name: str | None = None) -> SourceFolder:
        """A version folder; `name` (such as 15.6.1en) when the path itself is not so named.

        The GitHub copy names folders <version><region>; Forgejo nests them as
        game_data/<region>/<version>, and the fetch manifest gives the name.
        """
        name = name or path.name
        parsed = rawio.parse_folder_name(name)
        if parsed is None:
            raise BuildError(f"{name} is not a <version><region> folder name such as 14.7.0en")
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
    if column.transform == "minus2":
        return value - 2
    if column.transform == "div4":
        return rawio.trunc_div4(value)
    if column.transform == "zero_null":
        return None if value == 0 else value
    if column.transform == "star_level":
        if value < -1:
            raise BuildError(f"{column.table}.{column.name}: star value {value} is below -1")
        return None if value == -1 else value + 1
    if column.transform == "flag":
        if value not in (0, 1):
            raise BuildError(f"{column.table}.{column.name}: flag value {value} is not 0 or 1")
        return value == 1
    raise BuildError(f"{column.table}.{column.name}: unknown transform {column.transform}")


def _rule(rule: str, value: int) -> bool:
    if rule == "eq1":
        return value == 1
    if rule == "eq2":
        return value == 2
    if rule == "ne1":
        return value != 1
    if rule == "ne0":
        return value != 0
    if rule == "gt0":
        return value > 0
    raise BuildError(f"unknown rule {rule}")


UNIT_ABILITY_PARAMS = ("chance_pct", "duration_frames", "level", "value_pct", "threshold_pct",
                       "distance_min", "distance_width")


def ability_rows(abilities: tuple[Ability, ...], row: list[str],
                 param_names: tuple[str, ...] = UNIT_ABILITY_PARAMS) -> list[dict[str, Any]]:
    out = []
    for ab in abilities:
        present_value = rawio.cell(row, ab.present["raw_index"])
        if ab.present["rule"] == "ne0" and present_value not in (0, 1) and ab.kind == "flag":
            raise BuildError(f"ability {ab.ability}: value {present_value} is not 0 or 1")
        if not _rule(ab.present["rule"], present_value):
            continue
        if ab.when and not _rule(ab.when["rule"], rawio.cell(row, ab.when["raw_index"])):
            continue
        rec: dict[str, Any] = {"ability": ab.ability}
        rec.update(dict.fromkeys(param_names))
        for pname, spec in ab.params.items():
            if pname not in rec:
                raise BuildError(f"ability {ab.ability}: parameter {pname} is not a table column")
            value = rawio.cell(row, spec["raw_index"])
            if spec.get("transform", "raw") == "div4":
                value = rawio.trunc_div4(value)
            rec[pname] = value
        out.append(rec)
    return out


def form_count(n_rows: int, buy: list[str], picture_book: list[str] | None) -> int:
    """The form_count rule from docs/ID_SCHEME.md (D-60).

    The count is cell 2 of the unit's row in nyankoPictureBookData.csv (BCSFE reads it as
    the unit's total forms). A unit with no row there (the file can be shorter than the unit
    list) falls back to unitbuy.csv evolution evidence; names are no longer evidence, since a
    name or description in the files does not prove a form (Coastal Explorer Kanna, Baozi
    Cat). The stat file's rows bound the count (D-66): when the picture book names more forms
    than the file has rows (en, kr and tw 15.1.0 to 15.3.0 have such units), only the forms
    with stats are listed, and the unit is recorded in the state summary
    (`forms_beyond_stat_file`). A count below 1 or above 4 stops the build.
    """
    if n_rows <= 0:
        return 0
    if picture_book is not None:
        count = rawio.cell(picture_book, PICTURE_BOOK_FORMS)
        if not 1 <= count <= MAX_FORMS:
            raise BuildError(f"nyankoPictureBookData.csv gives {count} forms; expected 1 to "
                             f"{MAX_FORMS}")
        return min(count, n_rows)
    if n_rows == 1:
        return 1
    true_evidence = (rawio.cell(buy, BUY_TRUE_FORM_ID) != 0
                     or rawio.cell(buy, BUY_TRUE_FORM_LEVEL) != -1
                     or rawio.cell(buy, BUY_TRUE_FORM_OBTAIN_LEVEL) != -1)
    ultra_evidence = (rawio.cell(buy, BUY_ULTRA_FORM_ID) != 0
                      or rawio.cell(buy, BUY_ULTRA_FORM_LEVEL) != -1)
    count = 2
    if n_rows >= 3 and true_evidence:
        count = 3
        if n_rows >= 4 and ultra_evidence:
            count = 4
    return count


def forms_beyond_stat_file(data_local: Path) -> list[dict[str, int]]:
    """Units whose picture book count is above their stat file's rows (D-66), by unit_id."""
    book_path = data_local / PICTURE_BOOK_FILE
    book_rows = rawio.data_rows(book_path) if book_path.is_file() else []
    out = []
    for unit_id, path in rawio.unit_files(data_local).items():
        if unit_id >= len(book_rows):
            continue
        forms = rawio.cell(book_rows[unit_id], PICTURE_BOOK_FORMS)
        rows = len(rawio.data_rows(path)[:MAX_FORMS])
        if forms > rows:
            out.append({"unit_id": unit_id, "picture_book_forms": forms, "stat_file_rows": rows})
    return out


def is_placeholder(published: list[Any], cat_published: list[Any],
                   names: list[str | None]) -> bool:
    """The placeholder rule (D-61): unit 0's values again, with no name in the region.

    `published` holds, per listed form, every value this dataset would publish for it (stat
    columns and abilities); `cat_published` the same for unit 0's forms. The unit is a
    placeholder when each of its listed forms gives the same published values as unit 0's
    form in the same position, and the region's name file gives the unit no name at all
    (D-61; since D-66 the listed forms are compared, so a copy with fewer forms than unit 0,
    such as jp 15.7.2 unit 740, is caught too). Cells the dataset does not publish may
    differ (unit 788 in en, tw and jp has later default cells that unit 0's shorter rows
    lack).
    """
    if not published or any(n is not None for n in names):
        return False
    return published == cat_published[:len(published)] and len(published) <= len(cat_published)


def stage_id(family: str, map_index: int, stage_index: int) -> str:
    """The stage_id rule from docs/ID_SCHEME.md, for example RS-000-00."""
    return f"{family}-{map_index:03d}-{stage_index:02d}"


def _blank(row: list[str], index: int) -> bool:
    return index >= len(row) or row[index] == ""


def stage_rows(key: tuple[str, int, int], path: Path, registry: Registry
               ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """One stages row (without region keys) and its stage_spawns rows, for one stage file."""
    family, map_index, stage_index = key
    sid = stage_id(family, map_index, stage_index)
    _castle, line, spawns = rawio.stage_lines(path)
    srow: dict[str, Any] = {"stage_id": sid, "stage_family": family, "map_index": map_index,
                            "stage_index": stage_index}
    for col in registry.raw_columns("stages", STAGE_LINE_FILE):
        if col.name not in STAGE_DERIVED:
            srow[col.name] = _apply(col, line)
    base_raw = rawio.cell(line, registry.column("stages", "enemy_base_enemy_id").raw_index)
    base_enemy = base_raw - 2 if base_raw >= 2 else None
    srow["enemy_base_enemy_id"] = base_enemy
    timed = srow["time_limit_min"] > 0

    trigger_i = registry.column("stage_spawns", "base_hp_trigger").raw_index
    hp_i = registry.column("stage_spawns", "magnification_hp_pct").raw_index
    atk_i = registry.column("stage_spawns", "magnification_atk_pct").raw_index
    spawn_cols = [c for c in registry.raw_columns("stage_spawns", SPAWN_LINE_FILE)
                  if c.name not in SPAWN_DERIVED]
    out = []
    for line_index, raw in enumerate(spawns):
        row: dict[str, Any] = {"stage_id": sid, "line_index": line_index}
        for col in spawn_cols:
            row[col.name] = _apply(col, raw)
        trigger = rawio.cell(raw, trigger_i)
        hp_mag = DEFAULT_MAGNIFICATION if _blank(raw, hp_i) else rawio.cell(raw, hp_i)
        # Swap rule (BCU Stage.java line 224): outside timed stages, a trigger above 100 with
        # magnification 100 means the two fields are swapped.
        if not timed and trigger > 100 and hp_mag == DEFAULT_MAGNIFICATION:
            hp_mag, trigger = trigger, 100
        atk_mag = hp_mag if _blank(raw, atk_i) else rawio.cell(raw, atk_i)
        row["is_enemy_base"] = base_enemy is not None and row["enemy_id"] == base_enemy
        row["base_hp_trigger"] = 0 if row["is_enemy_base"] else trigger
        row["magnification_hp_pct"] = hp_mag
        row["magnification_atk_pct"] = atk_mag if atk_mag != 0 else hp_mag
        out.append(row)
    return srow, out


def linked_collections(registry: Registry) -> dict[int, str]:
    """Game collection number -> stage family, for the families whose link is known (D-44)."""
    return {e["map_option_collection"]: family for family, e in stage_families(registry).items()
            if e["map_option_collection"] is not None}


def header_cells(folder: Path, registry: Registry) -> dict[tuple[str, str], int]:
    """(table, column) -> cell, for every column with a raw_header, in this folder's files (D-69).

    The cell is where the column's raw_header sits in the first line of its raw file, so the
    _columns table can give the cell of the layout a build really read. Map_option.csv is read by
    its header row, so its cells may move between layouts (D-63). Stage_option.csv and
    Charagroup.csv are read by the registry's raw_index; if a name is missing or not at that
    index, their layout moved and the build stops, rather than reading the wrong cells.
    """
    names: dict[str, list[str]] = {}
    out: dict[tuple[str, str], int] = {}
    for c in registry.columns:
        if c.raw_header is None or c.raw_file is None:
            continue
        path = folder / c.raw_file
        if c.raw_file not in names:
            with _naming(path):
                names[c.raw_file] = rawio.header_names(path)
        found = [i for i, n in enumerate(names[c.raw_file]) if n == c.raw_header]
        if len(found) != 1:
            raise rawio.RawFormatError(
                f"{path.name}: its first line names {c.raw_header} {len(found)} times, expected "
                f"once ({c.table}.{c.name}); the file's layout changed, so read the new layout "
                "and record it with its source (docs/MAINTAINING.md)")
        if c.raw_file != MAP_OPTION_FILE and found[0] != c.raw_index:
            raise rawio.RawFormatError(
                f"{path.name}: {c.raw_header} is cell {found[0]}, but {c.table}.{c.name} reads "
                f"cell {c.raw_index}; the file's layout changed, so read the new layout and "
                "record it with its source (docs/MAINTAINING.md)")
        out[(c.table, c.name)] = found[0]
    return out


def stage_map_rows(data_local: Path, registry: Registry, stages: list[dict[str, Any]]
                   ) -> list[dict[str, Any]]:
    """One stage_maps row per map of a linked family that has stage files (D-44, D-45)."""
    path = data_local / "Map_option.csv"
    with _naming(path):
        index, option_rows = rawio.map_option(path)
    by_number = {rawio.cell(r, index["map_number"]): r for r in option_rows}
    star_cols = [registry.column("stage_maps", f"star_{k}_magnification_pct")
                 for k in range(1, MAX_STAR_LEVELS + 1)]
    family_to_collection = {f: c for c, f in linked_collections(registry).items()}
    maps = sorted({(s["stage_family"], s["map_index"]) for s in stages
                   if s["stage_family"] in family_to_collection})
    out = []
    for family, map_index in maps:
        number = family_to_collection[family] * MAP_NUMBER_FACTOR + map_index
        row = by_number.get(number)
        if row is None:
            raise BuildError(f"Map_option.csv has no line for map number {number} "
                             f"({family} map {map_index})")
        with _naming(path):
            count = rawio.cell(row, index["star_count"])
            if not 1 <= count <= MAX_STAR_LEVELS:
                raise BuildError(f"Map_option.csv map {number}: star count {count} is not 1 to "
                                 f"{MAX_STAR_LEVELS}")
            rec: dict[str, Any] = {"stage_family": family, "map_index": map_index,
                                   "star_count": count}
            for k, col in enumerate(star_cols, start=1):
                rec[col.name] = rawio.cell(row, index[f"star_{k}"]) if k <= count else None
        out.append(rec)
    return out


def stage_restriction_rows(data_local: Path, registry: Registry, stages: list[dict[str, Any]]
                           ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """stage_restrictions rows and a count of the Stage_option.csv rules by outcome.

    A rule of a linked family's map is listed once for each stage it applies to. Rules of
    other collections (the main chapters, which `stages` does not hold, and families whose
    link is UNKNOWN) are counted, not published.
    """
    path = data_local / "Stage_option.csv"
    with _naming(path):
        rules = rawio.option_rows(path)
    collections = linked_collections(registry)
    stage_numbers: dict[tuple[str, int], list[int]] = {}
    for s in stages:
        stage_numbers.setdefault((s["stage_family"], s["map_index"]), []).append(s["stage_index"])
    sid_col = registry.column("stage_restrictions", "applies_to_whole_map")
    cols = [c for c in registry.raw_columns("stage_restrictions", STAGE_OPTION_FILE)
            if c.name != "applies_to_whole_map"]
    position: dict[int, int] = {}
    out = []
    not_linked: dict[str, int] = {}
    for rule in rules:
        with _naming(path):
            number = rawio.cell(rule, 0)
            stage_number = rawio.cell(rule, sid_col.raw_index)
            values = {c.name: _apply(c, rule) for c in cols}
        rule_index = position.get(number, 0)
        position[number] = rule_index + 1
        collection, map_index = divmod(number, MAP_NUMBER_FACTOR)
        family = collections.get(collection)
        if family is None:
            key = str(collection)
            not_linked[key] = not_linked.get(key, 0) + 1
            continue
        numbers = sorted(stage_numbers.get((family, map_index), []))
        if not numbers:
            raise BuildError(f"Stage_option.csv names map number {number}, but {family} map "
                             f"{map_index} has no stage files")
        if stage_number == -1:
            targets = numbers
        elif stage_number in numbers:
            targets = [stage_number]
        else:
            raise BuildError(f"Stage_option.csv names stage {stage_number} of map number "
                             f"{number}, which has no stage file")
        for target in targets:
            out.append(dict(values, stage_id=stage_id(family, map_index, target),
                            rule_index=rule_index, applies_to_whole_map=stage_number == -1))
    linked = len(rules) - sum(not_linked.values())
    coverage = {"rules": len(rules), "rules_linked": linked,
                "rules_not_linked_by_collection": dict(sorted(not_linked.items(),
                                                              key=lambda kv: int(kv[0])))}
    return out, coverage


def unit_group_rows(data_local: Path, registry: Registry
                    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], set[int]]:
    """unit_groups and unit_group_members rows, and the group IDs left out (unknown type)."""
    path = data_local / "Charagroup.csv"
    id_col = registry.column("unit_groups", "unit_group_id")
    type_col = registry.column("unit_groups", "list_type")
    first_member = registry.column("unit_group_members", "unit_id").raw_index
    groups, members, unknown = [], [], set()
    for row in rawio.option_rows(path):
        with _naming(path):
            group_id = rawio.cell(row, id_col.raw_index)
            group_type = rawio.cell(row, type_col.raw_index)
            units = rawio.group_members(row, first_member)
        if group_type not in GROUP_LIST_TYPES:
            unknown.add(group_id)
            continue
        groups.append({"unit_group_id": group_id, "list_type": GROUP_LIST_TYPES[group_type]})
        for unit_id in sorted(set(units)):
            members.append({"unit_group_id": group_id, "unit_id": unit_id})
    return groups, members, unknown


def build_region(folder: SourceFolder, registry: Registry,
                 first_seen: dict[tuple[str, int], str] | None = None) -> dict[str, list[dict]]:
    """Build every clean table for one region folder."""
    data_local = folder.path / "DataLocal"
    res_local = folder.path / "resLocal"
    if not data_local.is_dir():
        raise BuildError(f"{folder.path}: no DataLocal folder")
    header_cells(folder.path, registry)  # stops the build if an option file's layout moved
    region, version = folder.region, folder.game_version
    lang = rawio.REGION_LANG[region]
    first_seen = first_seen or {}
    base = {"region": region, "game_version": version}

    unit_paths = rawio.unit_files(data_local)
    buy_rows = rawio.data_rows(data_local / "unitbuy.csv")
    level_rows = rawio.data_rows(data_local / "unitlevel.csv")
    book_path = data_local / PICTURE_BOOK_FILE
    if not book_path.is_file():
        raise BuildError(f"{folder.path.name}: DataLocal/{PICTURE_BOOK_FILE} is missing (the "
                         "form count comes from it, D-60)")
    book_rows = rawio.data_rows(book_path)
    if len(buy_rows) < len(unit_paths) or len(level_rows) < len(unit_paths):
        raise BuildError(f"{folder.path.name}: unitbuy.csv or unitlevel.csv has fewer rows than "
                         f"there are unit files ({len(unit_paths)})")
    if unit_paths and list(unit_paths) != list(range(len(unit_paths))):
        raise BuildError(f"{folder.path.name}: unit file numbers are not contiguous from 001")

    stat_cols = registry.raw_columns("unit_form_stats", UNIT_FILE)
    buy_cols = registry.raw_columns("units", UNITBUY_FILE)
    level_cols = registry.raw_columns("units", UNITLEVEL_FILE)

    units, forms, stats, abilities, names = [], [], [], [], []

    def published(path: Path) -> list[Any]:
        with _naming(path):
            return [([_apply(col, row) for col in stat_cols], ability_rows(registry.abilities, row))
                    for row in rawio.data_rows(path)]

    cat_published = published(unit_paths[0]) if 0 in unit_paths else []
    cat_count = (form_count(len(cat_published[:MAX_FORMS]), buy_rows[0],
                            book_rows[0] if book_rows else None) if cat_published else 0)
    for unit_id, path in unit_paths.items():
        rows = rawio.data_rows(path)[:MAX_FORMS]
        buy = buy_rows[unit_id]
        unit_names = rawio.form_names(res_local / f"Unit_Explanation{unit_id + 1}_{lang}.csv")
        try:
            count = form_count(len(rows), buy,
                               book_rows[unit_id] if unit_id < len(book_rows) else None)
        except (BuildError, rawio.RawFormatError) as exc:
            raise BuildError(f"unit_id {unit_id} ({path.name}, {PICTURE_BOOK_FILE} row "
                             f"{unit_id + 1}): {exc}") from exc
        if unit_id != 0 and is_placeholder(published(path)[:count], cat_published[:cat_count],
                                           unit_names):
            continue
        urow = dict(base, unit_id=unit_id, form_count=count,
                    first_seen_version=first_seen.get(("unit", unit_id), version))
        with _naming(data_local / "unitbuy.csv"):
            for col in buy_cols:
                urow[col.name] = _apply(col, buy)
        with _naming(data_local / "unitlevel.csv"):
            for col in level_cols:
                urow[col.name] = _apply(col, level_rows[unit_id])
        urow["rarity_label"] = RARITY_LABELS.get(urow["rarity_code"])
        units.append(urow)
        for form in range(count):
            row = rows[form]
            forms.append(dict(base, unit_id=unit_id, form=form, form_label=FORM_LABELS[form]))
            srow = dict(base, unit_id=unit_id, form=form)
            with _naming(path):
                for col in stat_cols:
                    srow[col.name] = _apply(col, row)
                recs = ability_rows(registry.abilities, row)
            stats.append(srow)
            for rec in recs:
                abilities.append(dict(base, unit_id=unit_id, form=form, **rec))
            if form < len(unit_names) and unit_names[form] is not None:
                names.append(dict(base, lang=lang, entity_type="unit_form", unit_id=unit_id,
                                  form=form, enemy_id=None, stage_id=None,
                                  name=unit_names[form]))

    enemy_rows = rawio.data_rows(data_local / "t_unit.csv", header_lines=2)
    enemy_stat_cols = registry.raw_columns("enemy_stats", ENEMY_FILE)
    enemy_trait_cols = registry.raw_columns("enemies", ENEMY_FILE)
    enemies, enemy_stats, enemy_abilities = [], [], []
    for enemy_id, row in enumerate(enemy_rows):
        with _naming(data_local / "t_unit.csv"):
            erow = dict(base, enemy_id=enemy_id,
                        first_seen_version=first_seen.get(("enemy", enemy_id), version))
            for col in enemy_trait_cols:
                erow[col.name] = _apply(col, row)
            enemies.append(erow)
            srow = dict(base, enemy_id=enemy_id)
            for col in enemy_stat_cols:
                srow[col.name] = _apply(col, row)
            for rec in ability_rows(registry.enemy_abilities, row, ENEMY_ABILITY_PARAMS):
                enemy_abilities.append(dict(base, enemy_id=enemy_id, **rec))
        enemy_stats.append(srow)
    for enemy_id, name in enumerate(rawio.enemy_names(res_local / "Enemyname.tsv")):
        if enemy_id < len(enemy_rows) and name is not None:
            names.append(dict(base, lang=lang, entity_type="enemy", unit_id=None, form=None,
                              enemy_id=enemy_id, stage_id=None, name=name))

    stages, spawns = [], []
    name_files: dict[str, dict[tuple[int, int], str]] = {}
    for key, path in rawio.stage_files(data_local).items():
        with _naming(path):
            srow, lines = stage_rows(key, path, registry)
        stages.append(dict(base, **srow))
        spawns.extend(dict(base, **line) for line in lines)
        family = key[0]
        if family not in name_files:
            fname = rawio.STAGE_NAME_FILE.get(family, family)
            name_files[family] = rawio.stage_names(res_local / f"StageName_{fname}_{lang}.csv")
        name = name_files[family].get((key[1], key[2]))
        if name is not None:
            names.append(dict(base, lang=lang, entity_type="stage", unit_id=None, form=None,
                              enemy_id=None, stage_id=srow["stage_id"], name=name))

    families = stage_families(registry)
    stage_family_rows = []
    for family in sorted({s["stage_family"] for s in stages}):
        if family not in families:
            raise BuildError(f"stage family {family} has no entry in registry/stage_families.yml")
        entry = families[family]
        stage_family_rows.append(dict(base, stage_family=family, label_en=entry["label_en"],
                                      label_ja=entry["label_ja"]))

    maps = [dict(base, **r) for r in stage_map_rows(data_local, registry, stages)]
    restrictions, _coverage = stage_restriction_rows(data_local, registry, stages)
    restrictions = [dict(base, **r) for r in restrictions]
    groups, members, unknown_groups = unit_group_rows(data_local, registry)
    named = {r["unit_group_id"] for r in restrictions if r["unit_group_id"] is not None}
    if named & unknown_groups:
        raise BuildError(f"a stage rule names unit group(s) {sorted(named & unknown_groups)} "
                         "whose type is not allow or deny (OQ-29)")
    groups = [dict(base, **r) for r in groups]
    members = [dict(base, **r) for r in members]

    tables = {"units": units, "unit_forms": forms, "unit_form_stats": stats,
              "unit_form_abilities": abilities, "enemies": enemies, "enemy_stats": enemy_stats,
              "names": names, "stages": stages, "stage_spawns": spawns,
              "stage_families": stage_family_rows, "stage_maps": maps,
              "stage_restrictions": restrictions, "unit_groups": groups,
              "unit_group_members": members, "enemy_abilities": enemy_abilities}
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
