"""Claim producers for bc-dataset docs.

Every number in README.md and docs/ comes from a committed output: samples/,
data/state/, LATEST.json, registry/columns.yml or registry/checks/.
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REGIONS = ("en", "jp", "kr", "tw")
CLEAN = ("units", "unit_forms", "unit_form_stats", "unit_form_abilities", "enemies",
         "enemy_stats", "names", "stages", "stage_spawns", "stage_families", "stage_maps",
         "stage_restrictions", "unit_groups", "unit_group_members", "enemy_abilities")


def _summary(region: str) -> dict:
    return json.loads((ROOT / "data" / "state" / region / "summary.json").read_text("utf-8"))


def _latest() -> dict:
    return json.loads((ROOT / "LATEST.json").read_text("utf-8"))


def _registry() -> dict:
    return yaml.safe_load((ROOT / "registry" / "columns.yml").read_text("utf-8"))


def _xcheck() -> dict:
    path = ROOT / "registry" / "checks" / "battlecatsinfo_crosscheck.yml"
    return yaml.safe_load(path.read_text("utf-8"))


def _xresult(region: str) -> dict:
    return next(r for r in _xcheck()["results"] if r["region"] == region)


def _num(n: int) -> str:
    return f"{n:,}"


def rows(region: str, table: str) -> Callable[[], str]:
    return lambda: _num(_summary(region)["rows"][table])


def version(region: str) -> Callable[[], str]:
    return lambda: _latest()["regions"][region]["game_version"]


def sha(region: str) -> Callable[[], str]:
    return lambda: _latest()["regions"][region]["asset_sha256"]


def agree(region: str, table: str, column: str) -> Callable[[], str]:
    def produce() -> str:
        r = _xresult(region)[table][column]
        return f"{_num(r['equal'])} of {_num(r['compared'])}"
    return produce


def agree_range(region: str, table: str) -> Callable[[], str]:
    def produce() -> str:
        pcts = [v["agreement_pct"] for v in _xresult(region)[table].values()]
        lo, hi = min(pcts), max(pcts)
        return f"{lo}%" if lo == hi else f"{lo}% to {hi}%"
    return produce


def column_count() -> str:
    return str(len(_registry()["columns"]))


def ability_count() -> str:
    return str(len(_registry()["abilities"]))


def enemy_ability_count() -> str:
    return str(len(_registry()["enemy_abilities"]))


def _items(reg: dict) -> list[dict]:
    """Every labelled registry item: columns, unit abilities and enemy abilities."""
    return reg["columns"] + reg["abilities"] + reg.get("enemy_abilities", [])


def _shown(entry: dict) -> str:
    """The label people read: cross-checked* while independence is unproven (D-41)."""
    return entry["verification"] + ("*" if entry.get("independence_unproven") else "")


def verification_count(label: str) -> Callable[[], str]:
    def produce() -> str:
        reg = _registry()
        return str(Counter(_shown(i) for i in _items(reg))[label])
    return produce


def status_count(label: str) -> Callable[[], str]:
    def produce() -> str:
        reg = _registry()
        return str(Counter(i["status"] for i in _items(reg))[label])
    return produce


def regional_difference_count() -> str:
    data = yaml.safe_load((ROOT / "registry" / "regional_differences.yml").read_text("utf-8"))
    return str(len(data["differences"]))


def _one(values: set[str], what: str) -> str:
    if len(values) != 1:
        raise ValueError(f"the regions disagree on the {what}: {sorted(values)}")
    return next(iter(values))


def source_commit() -> str:
    """The upstream commit of the current build, shortened to 7 characters (audit 4, A4-m1)."""
    commits = {r["source_commit"] for r in _latest()["regions"].values()}
    return _one(commits, "source commit")[:7]


def retrieved_date() -> str:
    """The day (UTC) the current build's files were fetched, from samples/<region>/_versions.csv."""
    days = set()
    for region in REGIONS:
        path = ROOT / "samples" / region / "_versions.csv"
        with path.open(encoding="utf-8", newline="") as fh:
            days.update(row["retrieved_utc"][:10] for row in csv.DictReader(fh))
    return _one(days, "retrieval day")


CLAIMS: dict[str, Callable[[], str]] = {
    "source-commit": source_commit,
    "retrieved-date": retrieved_date,
    "formcount-agree-en": agree("en", "units", "form_count"),
    "column-count": column_count,
    "ability-count": ability_count,
    "enemy-ability-count": enemy_ability_count,
    "regional-difference-count": regional_difference_count,
}
for _label in ("verified-in-game", "cross-checked", "single-source", "unverified"):
    CLAIMS[f"verification-{_label}"] = verification_count(_label)
CLAIMS["verification-cross-checked-star"] = verification_count("cross-checked*")
for _label in ("confirmed", "single-source"):
    CLAIMS[f"status-{_label}"] = status_count(_label)
for _region in REGIONS:
    CLAIMS[f"version-{_region}"] = version(_region)
    CLAIMS[f"sha-{_region}"] = sha(_region)
    for _table in CLEAN:
        CLAIMS[f"rows-{_region}-{_table}"] = rows(_region, _table)


def xcheck_version(region: str) -> Callable[[], str]:
    """The game version the battlecatsinfo consistency check was run on. The daily build
    refreshes data/state but not registry/checks/, so this can trail version-<region>."""
    return lambda: str(_xresult(region)["game_version"])


for _region in REGIONS:
    CLAIMS[f"xcheck-version-{_region}"] = xcheck_version(_region)
    for _table in ("unit_form_stats", "units", "enemy_stats", "names"):
        result = None
        try:
            result = _xresult(_region)[_table]
        except (StopIteration, FileNotFoundError, KeyError):
            continue
        for _col in result:
            CLAIMS[f"xcheck-{_region}-{_table}-{_col}"] = agree(_region, _table, _col)
        if result:
            CLAIMS[f"xcheck-range-{_region}-{_table}"] = agree_range(_region, _table)


def table_count(table: str, field: str, label: str) -> Callable[[], str]:
    def produce() -> str:
        reg = _registry()
        def value(e: dict) -> str:
            return _shown(e) if field == "verification" else e[field]
        if table == "abilities":
            return str(sum(1 for a in reg["abilities"] if value(a) == label))
        if table == "enemy_ability_list":
            return str(sum(1 for a in reg["enemy_abilities"] if value(a) == label))
        return str(sum(1 for c in reg["columns"] if c["table"] == table and value(c) == label))
    return produce


def not_published(raw_file: str) -> Callable[[], str]:
    def produce() -> str:
        for n in _registry()["not_published"]:
            if n["raw_file"] == raw_file:
                return str(len(n["raw_indices"]))
        return "0"
    return produce


for _table in CLEAN + ("abilities", "enemy_ability_list"):
    for _field, _labels in (("status", ("confirmed", "single-source")),
                            ("verification", ("cross-checked", "cross-checked*",
                                              "single-source"))):
        for _label in _labels:
            _key = _label.replace("*", "-star")
            CLAIMS[f"table-{_table}-{_field}-{_key}"] = table_count(_table, _field, _label)
for _name, _file in (("unit", "DataLocal/unitNNN.csv"), ("tunit", "DataLocal/t_unit.csv"),
                     ("unitbuy", "DataLocal/unitbuy.csv")):
    CLAIMS[f"notpub-{_name}"] = not_published(_file)


def _stage_result(region: str) -> dict:
    path = ROOT / "registry" / "checks" / "battlecatsinfo_stage_crosscheck.yml"
    doc = yaml.safe_load(path.read_text("utf-8"))
    return next(r for r in doc["results"] if r["region"] == region)


def stage_range(region: str, table: str) -> Callable[[], str]:
    def produce() -> str:
        pcts = [v["agreement_pct"] for v in _stage_result(region)[table].values()]
        lo, hi = min(pcts), max(pcts)
        return f"{lo}%" if lo == hi else f"{lo}% to {hi}%"
    return produce


def stage_number(region: str, field: str) -> Callable[[], str]:
    return lambda: _num(_stage_result(region)[field])


def stage_family_count() -> str:
    return str(len(_stage_result("jp")["family_pairing"]))


def stage_lines_compared(region: str) -> Callable[[], str]:
    return lambda: _num(_stage_result(region)["stage_spawns"]["enemy_id"]["compared"])


def stage_equal_lists(region: str) -> Callable[[], str]:
    def produce() -> str:
        r = _stage_result(region)
        return _num(r["stages_paired"] - r["stages_with_different_enemy_lists"])
    return produce


def stage_version(region: str) -> Callable[[], str]:
    """The game version the stage consistency check was run on (see xcheck_version)."""
    return lambda: str(_stage_result(region)["game_version"])


CLAIMS["stagecheck-family-count"] = stage_family_count
for _region in REGIONS:
    CLAIMS[f"stagecheck-version-{_region}"] = stage_version(_region)
    for _table in ("stages", "stage_spawns", "stage_names"):
        CLAIMS[f"stagecheck-range-{_region}-{_table}"] = stage_range(_region, _table)
    for _field in ("stages_paired", "stages_with_different_enemy_lists"):
        CLAIMS[f"stagecheck-{_region}-{_field}"] = stage_number(_region, _field)
    CLAIMS[f"stagecheck-{_region}-lines"] = stage_lines_compared(_region)
    CLAIMS[f"stagecheck-{_region}-equal_lists"] = stage_equal_lists(_region)


def unnamed(region: str, table: str) -> Callable[[], str]:
    return lambda: _num(_summary(region)["rows_without_name"][table])


for _region in REGIONS:
    for _table in ("units", "enemies", "stages"):
        CLAIMS[f"unnamed-{_region}-{_table}"] = unnamed(_region, _table)


# --- Second increment (D-43 to D-51) -------------------------------------------------------

def _pct_range(values: list[float]) -> str:
    lo, hi = min(values), max(values)
    return f"{lo}%" if lo == hi else f"{lo}% to {hi}%"


def enemy_ability_range(region: str, part: str) -> Callable[[], str]:
    def produce() -> str:
        res = _xresult(region)["enemy_abilities"][part]
        return _pct_range([v["agreement_pct"] for v in res.values()])
    return produce


def enemy_ability_compared(region: str, part: str) -> Callable[[], str]:
    """Enemies compared for presence, or ability rows compared for parameters."""
    def produce() -> str:
        res = _xresult(region)["enemy_abilities"][part]
        if part == "presence":
            return _num(next(iter(res.values()))["compared"])
        return _num(sum(v["compared"] for v in res.values()))
    return produce


def star_code_agree(region: str) -> Callable[[], str]:
    def produce() -> str:
        r = _xresult(region)["enemy_abilities"]["enemies"]["star_code"]
        return f"{_num(r['equal'])} of {_num(r['compared'])}"
    return produce


def stage_part_range(region: str, part: str, columns: tuple[str, ...] | None = None
                     ) -> Callable[[], str]:
    def produce() -> str:
        res = _stage_result(region)[part]
        cols = columns or tuple(res)
        return _pct_range([res[c]["agreement_pct"] for c in cols])
    return produce


def stage_part_compared(region: str, part: str, column: str) -> Callable[[], str]:
    return lambda: _num(_stage_result(region)[part][column]["compared"])


def stage_part_agree(region: str, part: str, column: str) -> Callable[[], str]:
    def produce() -> str:
        r = _stage_result(region)[part][column]
        return f"{_num(r['equal'])} of {_num(r['compared'])}"
    return produce


def linked_families(region: str) -> Callable[[], str]:
    def produce() -> str:
        links = _stage_result(region)["map_links"]
        return ", ".join(f"{f} {v['link']}" for f, v in sorted(links.items())
                         if v["link"] is not None)
    return produce


def linked_family_count(region: str) -> Callable[[], str]:
    return lambda: str(sum(1 for v in _stage_result(region)["map_links"].values()
                           if v["link"] is not None))


def unlinked_family_count(region: str) -> Callable[[], str]:
    return lambda: str(sum(1 for v in _stage_result(region)["map_links"].values()
                           if v["link"] is None))


def option_rules(region: str, field: str) -> Callable[[], str]:
    def produce() -> str:
        rules = _summary(region)["stage_option_rules"]
        if field == "not_linked":
            return _num(sum(rules["rules_not_linked_by_collection"].values()))
        return _num(rules[field])
    return produce


RULE_COLUMNS = ("star_level", "applies_to_whole_map", "rarity_mask", "deploy_limit",
                "first_row_only", "cost_min", "cost_max", "unit_group_id")
for _region in REGIONS:
    for _part in ("presence", "parameters"):
        CLAIMS[f"enemyab-{_region}-{_part}-range"] = enemy_ability_range(_region, _part)
        CLAIMS[f"enemyab-{_region}-{_part}-compared"] = enemy_ability_compared(_region, _part)
    CLAIMS[f"starcode-{_region}"] = star_code_agree(_region)
    CLAIMS[f"mapstars-{_region}-range"] = stage_part_range(_region, "map_stars")
    CLAIMS[f"mapstars-{_region}-compared"] = stage_part_compared(_region, "map_stars",
                                                                  "star_count")
    CLAIMS[f"rules-{_region}-range"] = stage_part_range(_region, "stage_restrictions",
                                                        RULE_COLUMNS)
    CLAIMS[f"rules-{_region}-compared"] = stage_part_compared(_region, "stage_restrictions",
                                                              "star_level")
    CLAIMS[f"rules-{_region}-maps"] = stage_number(_region, "stage_restriction_maps_compared")
    CLAIMS[f"groups-{_region}-type"] = stage_part_agree(_region, "unit_groups", "list_type")
    CLAIMS[f"groups-{_region}-members"] = stage_part_agree(_region, "unit_groups", "members")
    CLAIMS[f"links-{_region}"] = linked_families(_region)
    CLAIMS[f"links-{_region}-count"] = linked_family_count(_region)
    CLAIMS[f"links-{_region}-unknown-count"] = unlinked_family_count(_region)
    for _field in ("rules", "rules_linked", "not_linked"):
        CLAIMS[f"optionrules-{_region}-{_field}"] = option_rules(_region, _field)


# --- Wiki sample (registry/checks/wiki_sample_*.csv, D-54, D-55) ----------------------------

def _wiki_rows(sheet: str) -> list[dict]:
    import csv
    path = ROOT / "registry" / "checks" / f"wiki_sample_{sheet}.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def wiki_count(sheet: str, result: str | None) -> Callable[[], str]:
    def produce() -> str:
        rows = _wiki_rows(sheet)
        return _num(len(rows) if result is None else sum(r["result"] == result for r in rows))
    return produce


def wiki_column_count(sheet: str, column: str, result: str) -> Callable[[], str]:
    return lambda: _num(sum(r["column"] == column and r["result"] == result
                            for r in _wiki_rows(sheet)))


def wiki_labelled(table: str) -> Callable[[], str]:
    def produce() -> str:
        reg = _registry()
        return str(sum(1 for c in reg["columns"] if c["table"] == table
                       and "wiki_sample" in {s["source"] for s in c["sources"]}))
    return produce


for _sheet in ("units", "enemies", "stages"):
    CLAIMS[f"wiki-{_sheet}-rows"] = wiki_count(_sheet, None)
    for _result in ("match", "not shown", "differs"):
        CLAIMS[f"wiki-{_sheet}-{_result.replace(' ', '-')}"] = wiki_count(_sheet, _result)
for _col in ("spawn_count", "magnification_hp_pct", "base_hp_trigger", "boss_code",
             "first_spawn_frames"):
    for _result in ("match", "not shown"):
        CLAIMS[f"wiki-stages-{_col}-{_result.replace(' ', '-')}"] = wiki_column_count(
            "stages", _col, _result)
CLAIMS["wiki-enemies-tba-not-shown"] = wiki_column_count("enemies", "time_between_attacks_frames",
                                                         "not shown")
for _table in ("unit_form_stats", "enemy_stats", "stage_spawns"):
    CLAIMS[f"wiki-labelled-{_table}"] = wiki_labelled(_table)
