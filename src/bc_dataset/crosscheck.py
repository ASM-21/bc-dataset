"""Compare a build with battlecatsinfo's interpreted tables, value by value.

battlecatsinfo (MIT, https://github.com/battlecatsinfo/battlecatsinfo.github.io)
publishes TSV tables made by its own extractor, which is not public. Agreement
shows that we read the same raw index with the same scale; it is independent
of BCU and nyanko as a numeric check, but not of BCData, which all of them read.

Its tables are built from JP 15.7.1 and TW 15.5 (data/config.json at the pinned
commit), while the BCData GitHub copy holds JP 15.0.0 and EN/KR/TW 14.7.0, so
some disagreement is expected from balance changes between versions.

Run by a maintainer with a local checkout; not part of `make verify`.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Any

from .registry import Registry
from .validate import load_build

BCI_COMMIT = "4baf8c1b468230a14f9350d646f60d888e3fe75d"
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
            "enemy_stats": enemies.result(), "names": names.result()}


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


def compare_stages(region_dir: Path, bci_data: Path, registry: Registry) -> dict[str, Any]:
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
    return {"region": region, "game_version": tables["units"][0]["game_version"],
            "family_pairing": pairs, "stages_paired": paired,
            "stages_with_different_enemy_lists": differing,
            "stages": stage_t.result(), "stage_spawns": spawn_t.result(),
            "stage_names": name_t.result()}
