"""`bc-dataset match-tables`: the launch check that a fresh build holds the handed-over tables.

D-72. The launch run publishes only if this check passes.
The fixture builds stand in for both sides; data/handover is checked for its own shape only,
because a scheduled build moves samples/ and LATEST.json on while the reference stays put.
"""

from __future__ import annotations

import csv
import shutil

import pytest

from bc_dataset import cli, pipeline
from bc_dataset.tables import ALL_TABLE_NAMES
from tests.conftest import FIXTURE_INPUT, ROOT


@pytest.fixture()
def built(tmp_path, reg):
    out = tmp_path / "out"
    pipeline.build_all(FIXTURE_INPUT, out, reg, None)
    ref = tmp_path / "ref"
    for region_dir in out.iterdir():
        region = region_dir.name.split("-", 1)[0]
        (ref / region).mkdir(parents=True)
        shutil.copy(region_dir / "csv" / "_versions.csv", ref / region / "_versions.csv")
    return out, ref


def _edit(path, table, field, value):
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for r in rows:
        if r["table"] == table:
            r[field] = value
    with path.open("w", encoding="utf-8", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def test_equal_builds_match(built, capsys):
    out, ref = built
    problems, summary = pipeline.match_tables(out, ref)
    assert problems == [] and len(summary) == 2
    assert cli.main(["match-tables", "--out", str(out), "--reference", str(ref)]) == 0
    assert "all 15 tables equal" in capsys.readouterr().out


def test_columns_and_retrieval_time_are_not_compared(built):
    out, ref = built
    _edit(ref / "en" / "_versions.csv", "_columns", "csv_sha256", "0" * 64)
    _edit(ref / "en" / "_versions.csv", "units", "retrieved_utc", "2000-01-01T00:00:00Z")
    assert pipeline.match_tables(out, ref)[0] == []


def test_a_changed_table_stops_the_launch(built, capsys):
    out, ref = built
    _edit(ref / "jp" / "_versions.csv", "stage_spawns", "csv_sha256", "f" * 64)
    problems, _ = pipeline.match_tables(out, ref)
    assert len(problems) == 1 and "jp: stage_spawns differs" in problems[0]
    assert cli.main(["match-tables", "--out", str(out), "--reference", str(ref)]) == 1
    err = capsys.readouterr().err
    assert "DIFFERS jp: stage_spawns" in err and "do not publish" in err


def test_another_version_or_a_missing_region_stops_the_launch(built):
    out, ref = built
    _edit(ref / "en" / "_versions.csv", "units", "game_version", "0.0.9")
    shutil.copytree(ref / "jp", ref / "kr")
    problems, _ = pipeline.match_tables(out, ref)
    assert any("en: units is game version 0.1.0, the reference 0.0.9" in p for p in problems)
    assert any(p.startswith("kr: no build") for p in problems)


def test_handover_reference_is_the_four_handed_over_tables():
    """data/handover holds the handed-over zips' own _versions tables (run 43124596021)."""
    ref = ROOT / "data" / "handover"
    assert sorted(p.name for p in ref.iterdir() if p.is_dir()) == ["en", "jp", "kr", "tw"]
    for region in ("en", "jp", "kr", "tw"):
        with (ref / region / "_versions.csv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        assert sorted(r["table"] for r in rows) == sorted(set(ALL_TABLE_NAMES) - {"_versions"})
        assert {r["source_commit"] for r in rows} == {"8644713249966c10a880e056c2f3e58fe21cd4a3"}
        assert {r["game_version"] for r in rows} == {"15.7.2" if region == "jp" else "15.6.1"}
        assert all(len(r["csv_sha256"]) == 64 for r in rows)
