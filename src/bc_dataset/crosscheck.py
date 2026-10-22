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
            elif r["enemy_id"] < len(enemy) and enemy[r["enemy_id"]][col]:
                names.add("enemy_name", f"enemy {r['enemy_id']}", r["name"],
                          enemy[r["enemy_id"]][col])
    return {"region": region, "game_version": tables["units"][0]["game_version"],
            "unit_form_stats": stats.result(), "units": units.result(),
            "enemy_stats": enemies.result(), "names": names.result()}
