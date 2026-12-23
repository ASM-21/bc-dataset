"""The committed real-data outputs: samples/, LATEST.json and data/state/.

These were produced by the pipeline from BCData on Forgejo (the final build job of
docs/LIVE_DATA.md, D-68; earlier from the BCData GitHub copy). The tests check that they agree with
each other and with the registry; they do not re-read the raw data.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from bc_dataset import writers
from bc_dataset.pipeline import SAMPLE_ROWS
from bc_dataset.tables import ALL_TABLE_NAMES, column_order, dtypes, nullable_columns

ROOT = Path(__file__).resolve().parent.parent
LATEST = json.loads((ROOT / "LATEST.json").read_text(encoding="utf-8"))
REGIONS = sorted(LATEST["regions"])


def test_latest_lists_all_regions():
    assert REGIONS == ["en", "jp", "kr", "tw"]
    for region, entry in LATEST["regions"].items():
        assert entry["tag"] == f"{region}-{entry['game_version']}"
        assert entry["asset_name"] == f"bc-dataset-{region}-{entry['game_version']}.zip"
        # Before the launch run nothing is published; after it every region is (D-72).
        if entry["published"]:
            assert entry["asset_url"] == (f"{LATEST['dataset_repo']}/releases/download/"
                                          f"{entry['tag']}/{entry['asset_name']}")
        else:
            assert entry["asset_url"] is None


def test_latest_note_holds_once_releases_are_published():
    # The note is written by release.latest_json. Its D-3 wording ("asset_url is null while
    # releases are not published") stayed in LATEST.json after the launch run published every
    # region (health sweep 2026-12-23).
    from bc_dataset.release import latest_json

    assert "while releases are not published" not in LATEST["note"]
    assert latest_json([], published=True, previous=LATEST)["note"] == LATEST["note"]


@pytest.mark.parametrize("region", REGIONS)
@pytest.mark.parametrize("table", ALL_TABLE_NAMES)
def test_sample_csv_matches_json_and_registry(region, table, reg):
    base = ROOT / "samples" / region
    payload = json.loads((base / f"{table}.json").read_text(encoding="utf-8"))
    assert payload["region"] == region
    assert payload["game_version"] == LATEST["regions"][region]["game_version"]
    rows = writers.read_csv(base / f"{table}.csv", dtypes(reg, table), nullable_columns(table))
    assert rows == payload["rows"]
    assert 0 < len(rows) <= SAMPLE_ROWS
    with (base / f"{table}.csv").open(encoding="utf-8") as handle:
        assert next(csv.reader(handle)) == column_order(reg, table)


@pytest.mark.parametrize("region", REGIONS)
def test_state_matches_versions_sample(region):
    summary = json.loads((ROOT / "data" / "state" / region / "summary.json").read_text())
    versions = json.loads((ROOT / "samples" / region / "_versions.json").read_text())["rows"]
    assert summary["game_version"] == LATEST["regions"][region]["game_version"]
    for row in versions:
        if row["table"] in summary["rows"]:
            assert summary["rows"][row["table"]] == row["rows"]
        assert row["source_commit"] == LATEST["regions"][region]["source_commit"]
