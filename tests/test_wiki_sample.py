"""The recorded wiki sample (registry/checks/wiki_sample_*.csv) and the labels it supports.

D-54: a column that cites `wiki_sample` must have a sheet that passes its rule; the wiki's
independence from BCU is not shown, so such a column is cross-checked* (D-41), and its
registry status stays single-source. D-55: the rule for stage spawn columns.
"""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKS = ROOT / "registry" / "checks"
SHEETS = {"unit_form_stats": "wiki_sample_units.csv", "enemy_stats": "wiki_sample_enemies.csv",
          "stage_spawns": "wiki_sample_stages.csv"}
RESULTS = {"match", "not shown", "differs"}
STAGE_MIN_SHOWN = 20
# D-55: a not-shown row whose reason is an open question about the column (OQ-8) keeps the
# column single-source.
STAGE_HELD_BACK = {"first_spawn_frames"}


def _rows(sheet: str) -> list[dict[str, str]]:
    with (CHECKS / sheet).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _counts(sheet: str) -> dict[str, Counter]:
    out: dict[str, Counter] = {}
    for r in _rows(sheet):
        out.setdefault(r["column"], Counter())[r["result"]] += 1
    return out


def passes(table: str, column: str) -> bool:
    c = _counts(SHEETS[table]).get(column)
    if not c:
        return False
    if table == "stage_spawns":
        return (c["differs"] == 0 and c["match"] >= STAGE_MIN_SHOWN
                and column not in STAGE_HELD_BACK)
    return set(c) == {"match"}


def test_every_row_is_recorded_with_a_revision():
    for sheet in SHEETS.values():
        for r in _rows(sheet):
            assert r["result"] in RESULTS, (sheet, r)
            assert r["checked_on"] and r["checked_by"], (sheet, r)
            assert r["wiki_revision_url"].startswith(
                "https://battlecats.miraheze.org/w/index.php?title="), (sheet, r)
            assert "&oldid=" in r["wiki_revision_url"], (sheet, r)


def test_wiki_sample_is_cited_exactly_where_the_sheet_passes(reg):
    for c in reg.columns:
        cited = "wiki_sample" in {s["source"] for s in c.sources}
        if c.table in SHEETS:
            assert cited is passes(c.table, c.name), (c.table, c.name)
        else:
            assert not cited, (c.table, c.name)


def test_sampled_columns_are_cross_checked_star_and_not_confirmed(reg):
    for c in reg.columns:
        if "wiki_sample" in {s["source"] for s in c.sources}:
            assert c.label == "cross-checked*", c.name
            assert c.status == "single-source", c.name


def test_no_sampled_value_differs():
    for sheet in SHEETS.values():
        assert not [r for r in _rows(sheet) if r["result"] == "differs"], sheet


def test_attack_cooldown_convention_is_stated(reg):
    """The wiki's Attack CD is time_between_attacks_frames minus 1 (0 stays 0)."""
    for table in ("unit_form_stats", "enemy_stats"):
        meaning = reg.column(table, "time_between_attacks_frames").meaning
        assert "minus 1" in meaning and "289931" in meaning
    for r in _rows("wiki_sample_units.csv"):
        if r["column"] == "time_between_attacks_frames":
            ours = int(r["dataset_value"])
            assert str(max(ours - 1, 0)) in r["wiki_value"], r
