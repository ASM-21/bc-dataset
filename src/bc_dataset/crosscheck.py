"""Compare a build with battlecatsinfo's interpreted tables, value by value.

battlecatsinfo (MIT, https://github.com/battlecatsinfo/battlecatsinfo.github.io)
publishes TSV tables made by its own extractor, which is not public. Agreement
shows that we read the same raw index with the same scale. It is a consistency
check, not a second source: its main developer wrote on its issue 50 that most of
its formulas were referenced from Battle Cats Ultimate (decision D-53), so it
does not raise any label in registry/columns.yml.

Its tables are built from JP 15.7.1 and TW 15.5 (data/config.json at the pinned
commit). The build compared can be newer or older than that (the live build is
JP 15.7.2 and EN, KR and TW 15.6.1), so some disagreement is expected from
version and regional differences; docs/DECISIONS.md D-67 lists them.

Run by a maintainer with a local checkout; not part of `make verify`.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from .registry import Registry
from .validate import load_build

BCI_COMMIT = "4baf8c1b468230a14f9350d646f60d888e3fe75d"
# Written into both check files (registry/checks/battlecatsinfo_*crosscheck.yml).
CAVEAT = ("battlecatsinfo's tables are built from JP 15.7.1 and TW 15.5 (battlecatsinfo_versions), "
          "which can be newer or older than the build compared here, so mismatches can be version "
          "or regional differences. Its extractor is not public.")
UNIT_STATS = {"hp": "health_point", "knockbacks": "knockbacks", "speed": "speed",
              "attack_1_damage": "attack_power_1", "attack_2_damage": "attack_power_2",
              "attack_3_damage": "attack_power_3",
              "time_between_attacks_frames": "time_between_attacks", "range": "range",
              "cost_eoc1_raw": "price", "recharge_frames": "cd",
              "foreswing_frames": "preswing_1", "attack_2_foreswing_frames": "preswing_2",
              "attack_3_foreswing_frames": "preswing_3"}
UNITS = {"rarity_code": "rarity", "form_count": "form_count", "max_level": "max_base_level",
         "max_plus_level": "max_plus_level"}
ENEMY_STATS = {"hp": "health_point", "knockbacks": "knockbacks", "speed": "speed",
               "attack_1_damage": "attack_power_1", "attack_2_damage": "attack_power_2",
               "attack_3_damage": "attack_power_3",
               "time_between_attacks_frames": "time_between_attacks", "range": "range",
               "money_drop_raw": "earn", "foreswing_frames": "preswing_1",
               "attack_2_foreswing_frames": "preswing_2",
               "attack_3_foreswing_frames": "preswing_3"}
NAME_COLUMN = {"jp": "name_jp", "tw": "name_tw"}


def _tsv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE))


def _int(text: str) -> int | None:
    try:
        return int(text)
    except (TypeError, ValueError):
        return None


class Tally:
    def __init__(self) -> None:
        self.compared: dict[str, int] = defaultdict(int)
        self.equal: dict[str, int] = defaultdict(int)
        self.examples: dict[str, list[str]] = defaultdict(list)

    def add(self, column: str, key: str, ours: Any, theirs: Any) -> None:
        self.compared[column] += 1
        if ours == theirs:
            self.equal[column] += 1
        elif len(self.examples[column]) < 8:
            self.examples[column].append(f"{key}: ours {ours!r}, battlecatsinfo {theirs!r}")

    def result(self) -> dict[str, Any]:
        return {c: {"compared": self.compared[c], "equal": self.equal[c],
                    "agreement_pct": round(100.0 * self.equal[c] / self.compared[c], 1),
                    "mismatch_examples": self.examples[c]}
                for c in sorted(self.compared)}


def compare(region_dir: Path, bci_data: Path, registry: Registry) -> dict[str, Any]:
    region = region_dir.name.split("-", 1)[0]
    tables = load_build(region_dir, registry)
    catstat = _tsv(bci_data / "catstat.tsv")
    cat = _tsv(bci_data / "cat.tsv")
    enemy = _tsv(bci_data / "enemy.tsv")
    forms_by_id: dict[int, list[dict[str, str]]] = defaultdict(list)
    for row in catstat:
        forms_by_id[int(row["id"])].append(row)

    stats = Tally()
    for r in tables["unit_form_stats"]:
        theirs = forms_by_id.get(r["unit_id"], [])
        if r["form"] < len(theirs):
            for ours_col, their_col in UNIT_STATS.items():
                stats.add(ours_col, f"unit {r['unit_id']} form {r['form']}", r[ours_col],
                          _int(theirs[r["form"]][their_col]))
    units = Tally()
    plus_col = "max_plus_level_tw" if region == "tw" else "max_plus_level"
    for r in tables["units"]:
        if r["unit_id"] < len(cat):
            row = cat[r["unit_id"]]
            for ours_col, their_col in UNITS.items():
                their_col = plus_col if ours_col == "max_plus_level" else their_col
                value = _int(row[their_col])
                if ours_col == "max_plus_level" and value is None:
                    value = _int(row["max_plus_level"])
                units.add(ours_col, f"unit {r['unit_id']}", r[ours_col], value)
    enemies = Tally()
    for r in tables["enemy_stats"]:
        if r["enemy_id"] < len(enemy):
            row = enemy[r["enemy_id"]]
            if _int(row["id"]) != r["enemy_id"]:
                continue
            for ours_col, their_col in ENEMY_STATS.items():
                enemies.add(ours_col, f"enemy {r['enemy_id']}", r[ours_col], _int(row[their_col]))
    names = Tally()
    if region in NAME_COLUMN:
        col = NAME_COLUMN[region]
        for r in tables["names"]:
            if r["entity_type"] == "unit_form":
                theirs = forms_by_id.get(r["unit_id"], [])
                if r["form"] < len(theirs) and theirs[r["form"]][col]:
                    names.add("unit_form_name", f"unit {r['unit_id']} form {r['form']}",
                              r["name"], theirs[r["form"]][col])
            elif (r["entity_type"] == "enemy" and r["enemy_id"] < len(enemy)
                  and enemy[r["enemy_id"]][col]):
                names.add("enemy_name", f"enemy {r['enemy_id']}", r["name"],
                          enemy[r["enemy_id"]][col])
    return {"region": region, "game_version": tables["units"][0]["game_version"],
            "unit_form_stats": stats.result(), "units": units.result(),
            "enemy_stats": enemies.result(), "names": names.result(),
            "enemy_abilities": compare_enemy_abilities(tables, enemy, registry)}


# --- Stages (stages, stage_spawns, stage names) ------------------------------------------
#
# battlecatsinfo's stage.tsv keys a stage as category * 1,000,000 + map * 1,000 + stage,
# with its own category numbers, and writes most numbers in base 36. Its enemy lines are
# "enemy,count,first,respawn min,respawn max,base trigger,flags,magnification,cat deaths"
# (template/js/stage.js lines 1339 to 1416 at the pinned commit, read to learn the format).
# The family -> category pairing is not assumed: each family is paired with the category
# whose stages hold the same enemy lists most often, and the counts are reported.

SPAWN_COMPARE = ("enemy_id", "spawn_count", "first_spawn_frames", "respawn_min_frames",
                 "respawn_max_frames", "base_hp_trigger", "boss_code", "magnification_hp_pct",
                 "magnification_atk_pct", "cat_deaths_trigger", "is_enemy_base",
                 "first_spawn_after_trigger")
BCI_MAX_ENEMIES_CAP = 50


def _b36(text: str) -> int:
    return int(text, 36)


def _bci_line(text: str) -> dict[str, Any]:
    s = text.split(",") + [""] * 9
    mag = s[7]
    hp, atk = mag.split("+", 1) if "+" in mag else (mag, mag)
    hp_v = _b36(hp) if hp else 100
    first = int(s[2]) if s[2] else 0
    return {"enemy_id": _b36(s[0]), "spawn_count": int(s[1]) if s[1] else 0,
            "first_spawn_frames": abs(first), "first_spawn_after_trigger": first < 0,
            "respawn_min_frames": int(s[3]) if s[3] else None,
            "respawn_max_frames": int(s[4]) if s[4] else None,
            "base_hp_trigger": int(s[5]) if s[5] else 0,
            "boss_code": int(s[6][0]) if s[6] else 0,
            "is_enemy_base": len(s[6]) == 2,
            "magnification_hp_pct": hp_v, "magnification_atk_pct": _b36(atk) if atk else hp_v,
            "cat_deaths_trigger": int(s[8]) if s[8] else 0}


def load_bci_stages(bci_data: Path) -> dict[tuple[int, int, int], dict[str, str]]:
    out = {}
    for row in _tsv(bci_data / "stage.tsv"):
        ident = _b36(row["id"])
        out[(ident // 1_000_000, (ident // 1000) % 1000, ident % 1000)] = row
    return out


def pair_families(tables: dict[str, list[dict[str, Any]]],
                  bci: dict[tuple[int, int, int], dict[str, str]]) -> dict[str, dict[str, Any]]:
    """family -> {category, stages_with_equal_enemy_lists, stages_in_family}."""
    lines: dict[str, list[int]] = defaultdict(list)
    for r in tables["stage_spawns"]:
        lines[r["stage_id"]].append(r["enemy_id"])
    categories = sorted({k[0] for k in bci})
    votes: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    totals: dict[str, int] = defaultdict(int)
    for s in tables["stages"]:
        totals[s["stage_family"]] += 1
        ours = lines.get(s["stage_id"], [])
        for cat in categories:
            row = bci.get((cat, s["map_index"], s["stage_index"]))
            if row and [_b36(x.split(",")[0]) for x in row["enemy_lines"].split("|")] == ours:
                votes[s["stage_family"]][cat] += 1
    out = {}
    for family in sorted(totals):
        if votes[family]:
            cat, n = max(votes[family].items(), key=lambda kv: (kv[1], -kv[0]))
            out[family] = {"battlecatsinfo_category": cat, "stages_with_equal_enemy_lists": n,
                           "stages_in_family": totals[family]}
        else:
            out[family] = {"battlecatsinfo_category": None, "stages_with_equal_enemy_lists": 0,
                           "stages_in_family": totals[family]}
    return out


def compare_stages(region_dir: Path, bci_data: Path, registry: Registry,
                   raw_data_local: Path | None = None) -> dict[str, Any]:
    region = region_dir.name.split("-", 1)[0]
    tables = load_build(region_dir, registry)
    bci = load_bci_stages(bci_data)
    pairs = pair_families(tables, bci)
    by_stage: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in tables["stage_spawns"]:
        by_stage[r["stage_id"]].append(r)
    stage_t, spawn_t, name_t = Tally(), Tally(), Tally()
    paired = differing = 0
    names = {r["stage_id"]: r["name"] for r in tables["names"] if r["entity_type"] == "stage"}
    name_col = NAME_COLUMN.get(region)
    for s in tables["stages"]:
        cat = pairs[s["stage_family"]]["battlecatsinfo_category"]
        row = bci.get((cat, s["map_index"], s["stage_index"])) if cat is not None else None
        if row is None:
            continue
        paired += 1
        sid = s["stage_id"]
        stage_t.add("stage_width", sid, s["stage_width"], _int(row["len"]))
        stage_t.add("enemy_base_hp", sid, s["enemy_base_hp"], _int(row["health"]))
        stage_t.add("max_enemies", sid, min(s["max_enemies"], BCI_MAX_ENEMIES_CAP),
                    _int(row["max"]))
        if name_col and sid in names and row[name_col]:
            name_t.add("stage_name", sid, names[sid], row[name_col])
        theirs = [_bci_line(x) for x in row["enemy_lines"].split("|")]
        ours = by_stage.get(sid, [])
        if [r["enemy_id"] for r in ours] != [t["enemy_id"] for t in theirs]:
            differing += 1
            continue
        for o, t in zip(ours, theirs, strict=True):
            key = f"{sid} line {o['line_index']}"
            for col in SPAWN_COMPARE:
                if t[col] is None:
                    continue  # battlecatsinfo leaves an empty field
                if col == "first_spawn_after_trigger" and t["first_spawn_frames"] == 0:
                    continue  # a sign cannot show on 0
                spawn_t.add(col, key, o[col], t[col])
    result = {"region": region, "game_version": tables["units"][0]["game_version"],
              "family_pairing": pairs, "stages_paired": paired,
              "stages_with_different_enemy_lists": differing,
              "stages": stage_t.result(), "stage_spawns": spawn_t.result(),
              "stage_names": name_t.result()}
    result.update(compare_stage_options(tables, bci_data, registry))
    if raw_data_local is not None:
        by_family: dict[str, set[int]] = defaultdict(set)
        for s in tables["stages"]:
            by_family[s["stage_family"]].add(s["map_index"])
        result["map_links"] = map_links(raw_data_local, bci_data, pairs, by_family)
    return result


# --- Enemy abilities and star code (second increment, D-47, D-48) -------------------------
#
# battlecatsinfo's enemy.tsv writes abilities as "number@p1!p2..." or "number&value", joined by
# "|" (js/unit.js parseAbilities, lines 314 to 331), and immunities as a bit mask (template/js/
# unit.mjs lines 42 to 53). Ability numbers and parameter order were learned from template/js/
# unit.mjs (constants lines 56 to 103, accessors lines 1013 to 1097); nothing was copied.
# Each entry: ability -> (battlecatsinfo number, its parameters in order). A parameter written
# "distance_end" is distance_min + distance_width. None means a flag with no parameters, and a
# single string means one plain value after "&".
BCI_ENEMY_ABILITIES: dict[str, tuple[int, Any]] = {
    "knockback": (30, ["chance_pct"]), "freeze": (22, ["chance_pct", "duration_frames"]),
    "slow": (23, ["chance_pct", "duration_frames"]), "critical": (4, "chance_pct"),
    "base_destroyer": (3, None), "wave": (13, ["chance_pct", "level"]),
    "mini_wave": (12, ["chance_pct", "level"]),
    "weaken": (21, ["chance_pct", "value_pct", "duration_frames"]),
    "strengthen": (1, ["threshold_pct", "value_pct"]), "survive": (2, "chance_pct"),
    "wave_block": (16, None), "burrow": (34, ["count", "distance"]),
    "revive": (35, ["count", "duration_frames", "value_pct"]), "kamikaze": (37, None),
    "barrier": (38, ["hit_points"]),
    "warp": (31, ["chance_pct", "duration_frames", "distance_min"]),
    "curse": (33, ["chance_pct", "duration_frames"]),
    "savage_blow": (9, ["chance_pct", "value_pct"]),
    "dodge": (32, ["chance_pct", "duration_frames"]),
    "toxic": (36, ["chance_pct", "value_pct"]),
    "surge": (15, ["chance_pct", "distance_min", "distance_end", "level"]),
    "mini_surge": (14, ["chance_pct", "distance_min", "distance_end", "level"]),
    "aku_shield": (39, ["hit_points", "value_pct"]),
    "death_surge": (41, ["chance_pct", "distance_min", "distance_end", "level"]),
    "counter_surge": (40, None),
    "explosion": (45, ["chance_pct", "distance_min", "distance_end"]),
}
BCI_ENEMY_IMMUNITY_BITS = {"wave_immune": 1, "freeze_immune": 2, "slow_immune": 4,
                           "knockback_immune": 8, "surge_immune": 16, "weaken_immune": 32,
                           "warp_immune": 64, "curse_immune": 128, "explosion_immune": 1024}


def _bci_abilities(text: str) -> dict[int, Any]:
    out: dict[int, Any] = {}
    for part in text.split("|") if text else []:
        if "@" in part:
            key, rest = part.split("@", 1)
            out[int(key)] = [int(x) for x in rest.split("!")]
        else:
            key, rest = part.split("&", 1)
            out[int(key)] = int(rest) if rest else None
    return out


def _our_params(row: dict[str, Any], spec: Any) -> Any:
    if spec is None:
        return None
    if isinstance(spec, str):
        return row[spec]
    values = []
    for name in spec:
        if name == "distance_end":
            values.append(row["distance_min"] + row["distance_width"])
        else:
            values.append(row[name])
    return values


def compare_enemy_abilities(tables: dict[str, list[dict[str, Any]]],
                            enemy: list[dict[str, str]], registry: Registry) -> dict[str, Any]:
    """Presence of every enemy ability and immunity, its parameters, and star_code."""
    ours: dict[int, dict[str, dict[str, Any]]] = defaultdict(dict)
    for r in tables["enemy_abilities"]:
        ours[r["enemy_id"]][r["ability"]] = r
    keys = [a.ability for a in registry.enemy_abilities]
    presence, params, star = Tally(), Tally(), Tally()
    for e in tables["enemies"]:
        eid = e["enemy_id"]
        if eid >= len(enemy) or _int(enemy[eid]["id"]) != eid:
            continue
        row = enemy[eid]
        theirs = _bci_abilities(row["ability"])
        mask = _int(row["immunity"]) or 0
        star.add("star_code", f"enemy {eid}", e["star_code"], _int(row["star"]) or 0)
        for key in keys:
            mine = ours[eid].get(key)
            if key in BCI_ENEMY_IMMUNITY_BITS:
                presence.add(key, f"enemy {eid}", mine is not None,
                             bool(mask & BCI_ENEMY_IMMUNITY_BITS[key]))
                continue
            number, spec = BCI_ENEMY_ABILITIES[key]
            presence.add(key, f"enemy {eid}", mine is not None, number in theirs)
            if mine is not None and number in theirs and spec is not None:
                params.add(key, f"enemy {eid}", _our_params(mine, spec), theirs[number])
    return {"presence": presence.result(), "parameters": params.result(),
            "enemies": star.result()}


# --- Star levels, stage restrictions, unit groups and the map-number link (D-44 to D-46) --
#
# battlecatsinfo's map.tsv keys a map as category * 1000 + map, in base 36, with its own
# category numbers. Its "stars" field lists the star magnifications (empty means one level at
# 100%, js/stage.js line 139) and "limit" lists the map's Stage_option.csv rules as
# "star,stage,rarity,deploy,row,cost min,cost max,group" joined by "|" (js/stage.js line 51,
# template/js/stage.js lines 633 to 643). Unit groups are data/stage_scheme.json limit_groups.

LINK_MIN_SHARE = 0.9


def load_bci_maps(bci_data: Path) -> dict[int, dict[str, Any]]:
    out = {}
    for row in _tsv(bci_data / "map.tsv"):
        stars = [int(x) for x in row["stars"].split(",")] if row["stars"] else [100]
        limits = ([[int(x) for x in part.split(",")] for part in row["limit"].split("|")]
                  if row["limit"] else [])
        out[_b36(row["id"])] = {"stars": stars, "limit": limits}
    return out


def _bci_rule(raw: list[int]) -> dict[str, Any]:
    star, sid, rare, num, line, low, high, group = raw[:8]
    return {"star_level": None if star == -1 else star + 1,
            "applies_to_whole_map": sid == -1, "stage_index": None if sid == -1 else sid,
            "rarity_mask": rare or None, "deploy_limit": num or None,
            "first_row_only": line == 1, "cost_min": low or None, "cost_max": high or None,
            "unit_group_id": group or None}


RULE_COMPARE = ("star_level", "applies_to_whole_map", "stage_index", "rarity_mask",
                "deploy_limit", "first_row_only", "cost_min", "cost_max", "unit_group_id")


def _our_rules(tables: dict[str, list[dict[str, Any]]]
               ) -> dict[tuple[str, int], list[dict[str, Any]]]:
    """(family, map) -> rules in file order, one per rule_index."""
    by_map: dict[tuple[str, int], dict[int, dict[str, Any]]] = defaultdict(dict)
    for r in tables["stage_restrictions"]:
        family, map_text, stage_text = r["stage_id"].split("-")
        rule = by_map[(family, int(map_text))].setdefault(r["rule_index"], dict(r))
        rule["stage_index"] = None if r["applies_to_whole_map"] else int(stage_text)
    return {k: [v[i] for i in sorted(v)] for k, v in by_map.items()}


def compare_stage_options(tables: dict[str, list[dict[str, Any]]], bci_data: Path,
                          registry: Registry) -> dict[str, Any]:
    from .registry import stage_families
    families = stage_families(registry)
    maps = load_bci_maps(bci_data)
    stars, rules, groups = Tally(), Tally(), Tally()
    for r in tables["stage_maps"]:
        cat = families[r["stage_family"]]["battlecatsinfo_category"]
        theirs = maps.get(cat * 1000 + r["map_index"])
        if theirs is None:
            continue
        key = f"{r['stage_family']} map {r['map_index']}"
        stars.add("star_count", key, r["star_count"], len(theirs["stars"]))
        for k in range(1, 5):
            their = theirs["stars"][k - 1] if k <= len(theirs["stars"]) else None
            stars.add(f"star_{k}_magnification_pct", key, r[f"star_{k}_magnification_pct"], their)
    maps_compared = maps_with_other_rule_count = 0
    for (family, map_index), ours in sorted(_our_rules(tables).items()):
        cat = families[family]["battlecatsinfo_category"]
        theirs = maps.get(cat * 1000 + map_index)
        if theirs is None:
            continue
        maps_compared += 1
        if len(theirs["limit"]) != len(ours):
            maps_with_other_rule_count += 1
            continue
        for mine, raw in zip(ours, theirs["limit"], strict=True):
            other = _bci_rule(raw)
            key = f"{family} map {map_index} rule {mine['rule_index']}"
            for col in RULE_COMPARE:
                rules.add(col, key, mine[col], other[col])
    scheme = json.loads((bci_data / "stage_scheme.json").read_text(encoding="utf-8"))
    bci_groups = {int(k): v for k, v in scheme["limit_groups"].items()}
    members: dict[int, list[int]] = defaultdict(list)
    for r in tables["unit_group_members"]:
        members[r["unit_group_id"]].append(r["unit_id"])
    for g in tables["unit_groups"]:
        gid = g["unit_group_id"]
        if gid not in bci_groups:
            continue
        kind, units = bci_groups[gid]
        groups.add("list_type", f"group {gid}", g["list_type"],
                   {0: "allow", 2: "deny"}.get(kind, f"type {kind}"))
        groups.add("members", f"group {gid}", sorted(members[gid]), sorted(units))
    return {"map_stars": stars.result(), "stage_restrictions": rules.result(),
            "stage_restriction_maps_compared": maps_compared,
            "stage_restriction_maps_with_other_rule_count": maps_with_other_rule_count,
            "unit_groups": groups.result()}


def map_links(raw_data_local: Path, bci_data: Path, pairing: dict[str, dict[str, Any]],
              stage_maps_by_family: dict[str, set[int]]) -> dict[str, Any]:
    """Evidence for the family -> game collection number link (docs/ID_SCHEME.md, D-44).

    For each family and each collection number with as many Map_option.csv lines as the family
    has maps, count the maps whose Stage_option.csv rules and star list equal battlecatsinfo's
    map row for the paired category, and how many of those are informative (a rule, or a star
    list other than [100]). A link holds when one number is best alone, has at least one
    informative agreeing map, and agrees on at least 90% of the family's maps.
    """
    from . import rawio
    rules: dict[int, list[list[int]]] = defaultdict(list)
    for row in rawio.option_rows(raw_data_local / "Stage_option.csv"):
        rules[rawio.cell(row, 0)].append([rawio.cell(row, i) for i in range(1, 9)])
    stars = {}
    index, rows = rawio.map_option(raw_data_local / "Map_option.csv")
    for row in rows:
        n = rawio.cell(row, index["star_count"])
        stars[rawio.cell(row, index["map_number"])] = [rawio.cell(row, index[f"star_{i + 1}"])
                                                       for i in range(n)]
    per_collection: dict[int, int] = defaultdict(int)
    for number in stars:
        per_collection[number // 1000] += 1
    maps = load_bci_maps(bci_data)
    out = {}
    for family, info in sorted(pairing.items()):
        cat = info["battlecatsinfo_category"]
        family_maps = sorted(stage_maps_by_family.get(family, set()))
        candidates = []
        for number in sorted(per_collection):
            if cat is None or per_collection[number] != len(family_maps):
                continue
            equal = informative = 0
            for m in family_maps:
                theirs = maps.get(cat * 1000 + m)
                if theirs is None:
                    continue
                mine_rules = sorted(rules.get(number * 1000 + m, []))
                if mine_rules == sorted(theirs["limit"]) and \
                        stars.get(number * 1000 + m) == theirs["stars"]:
                    equal += 1
                    if theirs["limit"] or theirs["stars"] != [100]:
                        informative += 1
            candidates.append({"collection": number, "maps_equal": equal,
                               "maps_informative": informative})
        candidates.sort(key=lambda c: (-c["maps_equal"], -c["maps_informative"], c["collection"]))
        best = candidates[0] if candidates else None
        alone = best is not None and (len(candidates) == 1 or
                                      candidates[1]["maps_equal"] < best["maps_equal"])
        holds = (best is not None and alone and best["maps_informative"] >= 1
                 and best["maps_equal"] >= LINK_MIN_SHARE * len(family_maps))
        out[family] = {"maps_in_family": len(family_maps), "candidates": candidates[:3],
                       "link": best["collection"] if holds else None}
    return out
