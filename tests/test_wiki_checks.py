"""Small wiki check sheets of 2026-11-09 and 2026-11-11 (D-65): shape and results.

The dataset values in these sheets were compared with a full EN 14.7.0 build when recorded;
these tests keep the sheets honest (a revision link per row, no row that differs).
"""

from __future__ import annotations

import csv

import pytest

from tests.conftest import ROOT

SHEETS = ["wiki_stage_restrictions.csv", "wiki_enemy_abilities.csv"]


@pytest.mark.parametrize("name", SHEETS)
def test_sheet(name):
    rows = list(csv.DictReader((ROOT / "registry" / "checks" / name).open(encoding="utf-8")))
    assert rows
    for row in rows:
        assert "oldid=" in row["wiki_revision_url"]
        assert row["result"] in {"match", "partial match"}
        assert row["dataset_value"] and row["wiki_shows"]


def test_restriction_sheet_matches_the_unit_group_sample():
    # RC-081-01 uses group 2, which denies 289 and 300 in the committed build (samples).
    rows = list(csv.DictReader((ROOT / "samples" / "en" / "unit_group_members.csv")
                               .open(encoding="utf-8")))
    assert {r["unit_id"] for r in rows if r["unit_group_id"] == "2"} == {"289", "300"}
