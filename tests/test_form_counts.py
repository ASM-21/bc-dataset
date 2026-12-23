"""Form counts against the wiki evidence of 2026-11-09 (registry/checks/wiki_form_counts.csv).

The committed state (data/state/<region>/fingerprints.csv) lists every published form, so the
form count per unit can be checked without raw files. Two kinds of case are recorded (D-60):
units the old rule over-counted from a name in the files (Coastal Explorer Kanna, Baozi Cat),
and units whose extra form came after the dataset's version. Heracrist in en, kr and tw 14.7.0
and 15.6.1 is a `template match` (D-76): the wiki dates its True Form to version 13.6, and its
EN, TW and KR description tabs show two forms while only the JP tab shows a third. That is a
template, not a statement in words, so it is kept apart from `match`. Rows for a version the
committed state does not hold are skipped. The readings are for en, kr and tw 14.7.0 and 15.6.1
and jp 15.0.0 and 15.7.2; once the state moves past those versions every row skips until the
sheet is read again (docs/HUMAN_VERIFICATION.md, step 3).
"""

from __future__ import annotations

import csv
import json
from collections import Counter

import pytest

from tests.conftest import ROOT

SHEET = ROOT / "registry" / "checks" / "wiki_form_counts.csv"
ROWS = list(csv.DictReader(SHEET.open(encoding="utf-8")))


def _forms(region: str) -> Counter:
    counts: Counter = Counter()
    with (ROOT / "data" / "state" / region / "fingerprints.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["table"] == "unit_form_stats":
                counts[int(row["key"].split("/")[0])] += 1
    return counts


def _version(region: str) -> str:
    path = ROOT / "data" / "state" / region / "summary.json"
    return json.loads(path.read_text(encoding="utf-8"))["game_version"]


def test_sheet_shape():
    assert ROWS
    for row in ROWS:
        assert row["result"] in {"match", "template match", "open"}
        assert "oldid=" in row["wiki_revision_url"]
        assert row["dataset_forms"] == row["forms_expected"]


@pytest.mark.parametrize("row", ROWS, ids=lambda r: f"{r['region']}-{r['unit_id']}")
def test_dataset_form_count(row):
    if _version(row["region"]) != row["game_version"]:
        pytest.skip("the committed state holds another game version")
    assert _forms(row["region"])[int(row["unit_id"])] == int(row["forms_expected"])


def test_both_kinds_of_case_are_recorded():
    names = {(r["unit_id"], r["result"]) for r in ROWS}
    assert ("714", "match") in names and ("202", "match") in names  # former over-counts
    assert ("471", "template match") in names and ("471", "match") in names  # Heracrist
    heracrist = {(r["region"], r["result"]) for r in ROWS if r["unit_id"] == "471"}
    assert heracrist == {("jp", "match"), ("en", "template match"), ("kr", "template match"),
                         ("tw", "template match")}


def test_unit_788_placeholder_follows_the_wiki():
    # Stealth Cat, Stealth_Cat_(Special_Cat) revision 505198: exclusive to the Korean version,
    # with the stats kr has. en, tw and jp hold the Cat's values and no name: left out (D-61).
    for region in ("en", "tw", "jp"):
        assert 788 not in _forms(region), region
    assert _forms("kr")[788] == 2
