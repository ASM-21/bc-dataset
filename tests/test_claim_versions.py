"""Version labels next to numbers that belong to an older version.

The daily build refreshes data/state and every `version-<region>` claim, but not the
consistency checks in registry/checks/ (battlecatsinfo_crosscheck.yml and
battlecatsinfo_stage_crosscheck.yml), nor the wiki form count readings. A sentence that puts a
current `version-<region>` marker beside a check figure therefore starts to claim the check was
run on a version it was not run on. These tests keep the two apart.
"""

from __future__ import annotations

import csv
import re
from collections import Counter

import pytest

from tests.conftest import ROOT

MARKER = re.compile(r"<!-- claim:([\w-]+) -->")
# Agreement figures from registry/checks/ (claims/dataset.py). links-* (which stage families
# have a known map link) and optionrules-* (read from data/state) are not agreement figures.
CHECK_FAMILIES = ("xcheck-", "stagecheck-", "enemyab-", "starcode-", "mapstars-", "rules-",
                  "groups-", "formcount-")
# Records of what happened (decisions, audits, progress) quote old statements on purpose.
RECORDS = {"DECISIONS.md", "AUDIT.md", "PROGRESS.md"}
DOCS = sorted([ROOT / "README.md",
               *(p for p in (ROOT / "docs").glob("*.md") if p.name not in RECORDS)])


def _lines():
    for path in DOCS:
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            yield path.relative_to(ROOT).as_posix(), no, line


def test_check_figures_are_labelled_with_the_checked_version():
    bad = []
    for name, no, line in _lines():
        ids = MARKER.findall(line)
        is_check = any(i.startswith(CHECK_FAMILIES) for i in ids)
        current = [i for i in ids if re.fullmatch(r"version-(en|jp|kr|tw)", i)]
        if is_check and current:
            bad.append(f"{name}:{no} uses {current} beside a check figure; use "
                       "xcheck-version-<region> or stagecheck-version-<region>")
    assert not bad, "\n".join(bad)


SHEET = list(csv.DictReader((ROOT / "registry" / "checks" / "wiki_form_counts.csv")
                            .open(encoding="utf-8")))
NAMES = {r["en_name"]: int(r["unit_id"]) for r in SHEET}
FORMS_IN = re.compile(r"(\d+) (?:forms )?in (EN|JP|KR|TW) "
                      r"(?:<!-- claim:[\w-]+ -->)?(\d+\.\d+\.\d+)")


def _state(region: str) -> tuple[str, Counter]:
    import json
    summary = json.loads((ROOT / "data" / "state" / region / "summary.json")
                         .read_text(encoding="utf-8"))
    counts: Counter = Counter()
    with (ROOT / "data" / "state" / region / "fingerprints.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["table"] == "unit_form_stats":
                counts[int(row["key"].split("/")[0])] += 1
    return summary["game_version"], counts


def _form_count_sentences():
    for name, no, line in _lines():
        for sentence in re.split(r"(?<=\.)\s+", line):
            units = [uid for n, uid in NAMES.items() if n in sentence]
            if len(units) == 1 and FORMS_IN.search(sentence):
                yield f"{name}:{no}", units[0], sentence


CASES = list(_form_count_sentences())


def test_form_count_examples_are_found():
    assert CASES, "no 'N forms in REGION version' example found; update this test"


@pytest.mark.parametrize("where,unit_id,sentence", CASES, ids=[c[0] for c in CASES])
def test_form_count_examples_match_the_sheet_or_the_tables(where, unit_id, sentence):
    """'Voli had 3 forms in EN 15.6.1': true for that version in the wiki sheet, or in the
    committed tables when the version named is the one they hold."""
    for n, region, version in FORMS_IN.findall(sentence):
        region = region.lower()
        rows = [r for r in SHEET if r["region"] == region and r["game_version"] == version
                and int(r["unit_id"]) == unit_id]
        state_version, counts = _state(region)
        if rows:
            assert int(rows[0]["forms_expected"]) == int(n), f"{where}: {sentence}"
        elif version == state_version:
            assert counts[unit_id] == int(n), (
                f"{where}: says {n} forms in {region} {version}, the tables hold "
                f"{counts[unit_id]}: {sentence}")
