"""Build the SYNTHETIC fixtures and check values, determinism and the gates.

Expected values were worked out by hand from the fixture files (see
fixtures/SYNTHETIC_bcdata/README.md). They test plumbing, not game facts.
"""

from __future__ import annotations

import dataclasses
import json
import shutil
import zipfile
from pathlib import Path

import pytest

from bc_dataset import build, pipeline, release, state, validate, writers
from bc_dataset.registry import Registry
from tests.conftest import FIXTURE_INPUT, ROOT, build_fixtures

# (table, key, column) -> value, for region en, version 0.1.0
EXPECTED = {
    ("units", (0,), "form_count"): 2,
    ("units", (1,), "form_count"): 3,
    ("units", (2,), "form_count"): 1,
    ("units", (1,), "rarity_code"): 4,
    ("units", (1,), "rarity_label"): "Uber Super Rare",
    ("units", (0,), "max_level"): 20,
    ("units", (0,), "max_plus_level"): 90,
    ("units", (0,), "growth_pct_lv061_070"): 10,
    ("unit_form_stats", (0, 0), "hp"): 1000,
    ("unit_form_stats", (0, 1), "hp"): 2000,
    ("unit_form_stats", (0, 0), "time_between_attacks_frames"): 60,
    ("unit_form_stats", (0, 0), "recharge_frames"): 600,
    ("unit_form_stats", (0, 0), "cost_eoc1_raw"): 100,
    ("unit_form_stats", (0, 0), "foreswing_frames"): 12,
    ("unit_form_stats", (0, 0), "targets_red"): True,
    ("unit_form_stats", (1, 0), "area_attack"): True,
    ("unit_form_stats", (1, 0), "long_distance_start"): 300,
    ("unit_form_stats", (1, 0), "long_distance_width"): -500,
    ("unit_form_stats", (1, 0), "attack_2_damage"): 100,
    ("unit_form_stats", (1, 0), "attack_2_foreswing_frames"): 30,
    ("unit_form_stats", (2, 0), "hp"): 500,
    ("unit_form_stats", (2, 0), "attack_2_damage"): 0,
    ("enemy_stats", (0,), "time_between_attacks_frames"): 80,
    ("enemy_stats", (1,), "money_drop_raw"): 300,
    ("enemy_stats", (2,), "attack_2_damage"): 500,
    ("enemy_stats", (2,), "attack_2_foreswing_frames"): 60,
    ("enemies", (0,), "trait_traitless"): True,
    ("enemies", (1,), "trait_red"): True,
    ("enemies", (1,), "trait_witch"): True,
    ("enemies", (2,), "trait_aku"): True,
}
KEYS = {"units": ("unit_id",), "unit_form_stats": ("unit_id", "form"),
        "enemy_stats": ("enemy_id",), "enemies": ("enemy_id",)}


def check_expectations(tables: dict[str, list[dict]]) -> list[str]:
    problems = []
    for (table, key, column), want in EXPECTED.items():
        rows = [r for r in tables[table] if tuple(r[k] for k in KEYS[table]) == key]
        if len(rows) != 1:
            problems.append(f"{table}{key}: {len(rows)} rows")
        elif rows[0][column] != want:
            problems.append(f"{table}{key}.{column}: got {rows[0][column]!r}, want {want!r}")
    return problems


def en_tables(out: Path, reg) -> dict[str, list[dict]]:
    return validate.load_build(out / "en-0.1.0", reg)


def test_expected_values(fixture_build, reg):
    assert check_expectations(en_tables(fixture_build, reg)) == []


def test_abilities(fixture_build, reg):
    rows = en_tables(fixture_build, reg)["unit_form_abilities"]
    got = {(r["unit_id"], r["form"], r["ability"]): r for r in rows}
    assert got[(0, 0, "freeze")]["chance_pct"] == 30
    assert got[(0, 0, "freeze")]["duration_frames"] == 60
    assert (0, 0, "strong_against") in got
    assert got[(1, 0, "mini_wave")]["level"] == 2
    assert (1, 0, "wave") not in got
    assert got[(1, 1, "wave")]["level"] == 3
    surge = got[(1, 2, "surge")]
    assert (surge["chance_pct"], surge["distance_min"], surge["distance_width"],
            surge["level"]) == (50, 400, 200, 2)
    assert (got[(1, 2, "strengthen")]["threshold_pct"],
            got[(1, 2, "strengthen")]["value_pct"]) == (50, 100)
    assert (1, 2, "wave_immune") in got
    assert len(rows) == 9


def test_names(fixture_build, reg):
    en = [r for r in en_tables(fixture_build, reg)["names"] if r["entity_type"] != "stage"]
    assert [(r["entity_type"], r["unit_id"], r["form"], r["enemy_id"]) for r in en] == [
        ("enemy", None, None, 0), ("enemy", None, None, 1),
        ("unit_form", 0, 0, None), ("unit_form", 0, 1, None), ("unit_form", 1, 0, None),
        ("unit_form", 1, 1, None), ("unit_form", 1, 2, None), ("unit_form", 2, 0, None)]
    jp = validate.load_build(fixture_build / "jp-0.1.1", reg)["names"]
    assert {r["lang"] for r in jp} == {"ja"}
    assert [r["name"] for r in jp if r["unit_id"] == 1] == [
        "SYNTHETIC Cat B", "SYNTHETIC Cat B2", "SYNTHETIC Cat B3"]


def test_unpublished_raw_values_never_leak(fixture_build):
    for path in fixture_build.rglob("*"):
        if path.suffix in (".csv", ".json"):
            assert "7777777" not in path.read_text(encoding="utf-8"), path


def test_gates_pass_on_fixtures(fixture_build, reg):
    assert pipeline.validate_all(fixture_build, reg, None, ROOT / "registry" /
                                 "regional_differences.yml") == []


def test_csv_parquet_json_round_trip(fixture_build, reg):
    from bc_dataset.tables import ALL_TABLE_NAMES, dtypes, nullable_columns
    for name in ALL_TABLE_NAMES:
        d = fixture_build / "en-0.1.0"
        rows = json.loads((d / "json" / f"{name}.json").read_text())["rows"]
        assert rows == writers.read_csv(d / "csv" / f"{name}.csv", dtypes(reg, name),
                                        nullable_columns(name))
        assert rows == writers.read_parquet(d / "parquet" / f"{name}.parquet")


def _all_bytes(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file()}


def test_build_and_release_are_deterministic(tmp_path, reg):
    a = build_fixtures(tmp_path / "a", reg)
    b = build_fixtures(tmp_path / "b", reg)
    assert _all_bytes(a) == _all_bytes(b)
    dict_path = ROOT / "docs" / "DATA_DICTIONARY.md"
    ra = pipeline.release_all(a, tmp_path / "a" / "dist", reg.path, dict_path)
    rb = pipeline.release_all(b, tmp_path / "b" / "dist", reg.path, dict_path)
    assert [e["asset_sha256"] for e in ra] == [e["asset_sha256"] for e in rb]


def test_release_dry_run_assets(fixture_build, reg, tmp_path):
    entries = pipeline.release_all(fixture_build, tmp_path / "dist", reg.path,
                                   ROOT / "docs" / "DATA_DICTIONARY.md")
    assert [e["tag"] for e in entries] == ["en-0.1.0", "jp-0.1.1"]
    tag_dir = tmp_path / "dist" / "en-0.1.0"
    assert sorted(p.name for p in tag_dir.iterdir()) == ["SHA256SUMS",
                                                        "bc-dataset-en-0.1.0.zip"]
    sums = (tag_dir / "SHA256SUMS").read_text().split()
    assert sums == [writers.sha256_file(tag_dir / "bc-dataset-en-0.1.0.zip"),
                    "bc-dataset-en-0.1.0.zip"]
    with zipfile.ZipFile(tag_dir / "bc-dataset-en-0.1.0.zip") as zf:
        names = zf.namelist()
        assert names == sorted(names)
        for table in ("units", "unit_forms", "unit_form_stats", "unit_form_abilities",
                      "enemies", "enemy_stats", "names", "_columns", "_versions"):
            for sub, ext in (("csv", "csv"), ("parquet", "parquet"), ("json", "json")):
                assert f"{sub}/{table}.{ext}" in names
        for extra in ("PROVENANCE.json", "registry/columns.yml", "DATA_DICTIONARY.md",
                      "README.txt"):
            assert extra in names
        assert "Not affiliated with or endorsed by PONOS" in zf.read("README.txt").decode()
    latest = release.latest_json(entries, published=False)
    assert latest["regions"]["en"]["asset_url"] is None
    assert latest["regions"]["en"]["asset_sha256"] == sums[0]
    published = release.latest_json(entries, published=True)
    assert published["regions"]["en"]["asset_url"].endswith(
        "/releases/download/en-0.1.0/bc-dataset-en-0.1.0.zip")


def test_published_entry_is_not_overwritten_by_a_rebuild():
    # Stage 3 audit: a rebuild of an already published tag has a new retrieval
    # time, so a new zip hash; the workflow does not replace the release, so
    # LATEST.json must keep the published hash or bcds.py rejects the download.
    old = {"region": "en", "game_version": "0.1.0", "tag": "en-0.1.0",
           "asset_name": "bc-dataset-en-0.1.0.zip", "asset_sha256": "a" * 64,
           "source_commit": "c1", "source_repo": "r"}
    first = release.latest_json([old], published=True)
    rebuilt = dict(old, asset_sha256="b" * 64)
    for published in (False, True):
        again = release.latest_json([rebuilt], published=published, previous=first)
        assert again["regions"]["en"] == first["regions"]["en"]
    newer = dict(rebuilt, game_version="0.2.0", tag="en-0.2.0",
                 asset_name="bc-dataset-en-0.2.0.zip")
    moved = release.latest_json([newer], published=False, previous=first)
    assert moved["regions"]["en"]["tag"] == "en-0.2.0"
    assert moved["regions"]["en"]["asset_sha256"] == "b" * 64
    unpublished = release.latest_json([old], published=False)
    assert release.latest_json([rebuilt], published=False, previous=unpublished)[
        "regions"]["en"]["asset_sha256"] == "b" * 64


def test_mislabelled_registry_is_caught(tmp_path, reg):
    """Swap the raw index of unit_form_stats.hp in a copy of the registry."""
    cols = tuple(dataclasses.replace(c, raw_index=1)
                 if (c.table, c.name) == ("unit_form_stats", "hp") else c for c in reg.columns)
    bad = Registry(path=reg.path, raw=reg.raw, columns=cols, abilities=reg.abilities)
    out = tmp_path / "bad"
    pipeline.build_all(FIXTURE_INPUT, out, bad, None)
    problems = check_expectations(validate.load_build(out / "en-0.1.0", bad))
    assert any("unit_form_stats(0, 0).hp" in p for p in problems)


# --- gates ---------------------------------------------------------------

def _copy(fixture_build: Path, tmp_path: Path) -> Path:
    dest = tmp_path / "copy"
    shutil.copytree(fixture_build, dest)
    return dest


def _edit_json(path: Path, fn) -> None:
    payload = json.loads(path.read_text())
    fn(payload)
    path.write_text(writers.json_text(payload))


def test_gate_catches_duplicate_key(fixture_build, reg, tmp_path):
    d = _copy(fixture_build, tmp_path)
    _edit_json(d / "en-0.1.0" / "json" / "units.json",
               lambda p: p["rows"].append(dict(p["rows"][0])))
    keys = {f.key for f in validate.check_region(d / "en-0.1.0", reg, None)}
    assert "gate-keys-en" in keys
    assert "gate-formats-en" in keys


def test_gate_catches_broken_foreign_key(fixture_build, reg, tmp_path):
    d = _copy(fixture_build, tmp_path)
    tables = validate.load_build(d / "en-0.1.0", reg)
    tables["unit_form_stats"][0]["unit_id"] = 99
    fails = validate.check_keys(tables, "en")
    assert any("point to no unit_forms row" in f.message for f in fails)


def test_gate_catches_out_of_range_value(fixture_build, reg, tmp_path):
    d = _copy(fixture_build, tmp_path)
    _edit_json(d / "en-0.1.0" / "json" / "unit_form_abilities.json",
               lambda p: p["rows"][0].update(chance_pct=130))
    keys = {f.key for f in validate.check_region(d / "en-0.1.0", reg, None)}
    assert "gate-schema-en" in keys


def test_gate_catches_unregistered_column(fixture_build, reg, tmp_path):
    d = _copy(fixture_build, tmp_path)
    _edit_json(d / "en-0.1.0" / "json" / "enemy_stats.json",
               lambda p: [r.update(raw_index_20=0) for r in p["rows"]])
    keys = {f.key for f in validate.check_region(d / "en-0.1.0", reg, None)}
    assert {"gate-schema-en", "gate-registry-en"} <= keys


def test_gate_catches_row_count_drop_and_changes(fixture_build, reg, tmp_path):
    tables = validate.load_build(fixture_build / "en-0.1.0", reg)
    prev = {"summary": {"game_version": "0.1.0",
                        "rows": {"units": 30, "enemy_stats": 3}},
            "fingerprints": {"enemy_stats": {"0": "x", "1": "y", "2": "z"}}}
    fails = validate.check_against_previous(tables, prev, "0.1.0", "en")
    keys = {f.key for f in fails}
    assert keys == {"gate-rowcount-en", "gate-changed-en"}


def test_gate_catches_version_going_back(fixture_build, reg):
    tables = validate.load_build(fixture_build / "en-0.1.0", reg)
    prev = {"summary": {"game_version": "0.2.0", "rows": {}}, "fingerprints": {}}
    keys = {f.key for f in validate.check_against_previous(tables, prev, "0.1.0", "en")}
    assert keys == {"gate-version-en"}


def test_gate_passes_against_own_state(fixture_build, reg, tmp_path):
    state.save(tmp_path / "state", "en", "0.1.0", "SYNTHETIC",
               {k: v for k, v in validate.load_build(fixture_build / "en-0.1.0", reg).items()})
    prev = state.load(tmp_path / "state", "en")
    assert validate.check_region(fixture_build / "en-0.1.0", reg, prev) == []


def test_regions_gate(fixture_build, reg, tmp_path):
    en = validate.load_build(fixture_build / "en-0.1.0", reg)
    jp = validate.load_build(fixture_build / "jp-0.1.1", reg)
    allowed = tmp_path / "none.yml"
    # different versions are not compared
    assert validate.check_regions({"en": ("0.1.0", en), "jp": ("0.1.1", jp)}, allowed) == []
    changed = json.loads(json.dumps(jp))
    changed["unit_form_stats"][0]["hp"] = 1
    fails = validate.check_regions({"en": ("0.1.0", en), "jp": ("0.1.0", changed)}, allowed)
    assert [f.key for f in fails] == ["gate-regions-en-jp"]
    allowed.write_text("differences:\n- {table: unit_form_stats, key: 0/0, regions: [en, jp],"
                       " columns: [hp]}\n")
    assert validate.check_regions({"en": ("0.1.0", en), "jp": ("0.1.0", changed)},
                                  allowed) == []


def test_regions_gate_warns_about_a_difference_that_no_longer_occurs(fixture_build, reg,
                                                                     tmp_path, capsys,
                                                                     monkeypatch):
    """D-70 (audit 4 A4-m7): a listed difference that does not occur is reported, not failed."""
    import shutil

    from bc_dataset import cli
    en = validate.load_build(fixture_build / "en-0.1.0", reg)
    jp = validate.load_build(fixture_build / "jp-0.1.1", reg)
    changed = json.loads(json.dumps(jp))
    changed["unit_form_stats"][0]["hp"] = 1
    allowed = tmp_path / "allowed.yml"
    allowed.write_text("differences:\n- {table: unit_form_stats, key: 0/0, regions: [en, jp],"
                       " columns: [hp]}\n- {table: units, key: '1', regions: [en, jp],"
                       " columns: [max_plus_level]}\n- {table: units, key: '1', regions: [kr, tw],"
                       " columns: [max_plus_level]}\n")
    warnings: list[str] = []
    builds = {"en": ("0.1.0", en), "jp": ("0.1.0", changed)}
    assert validate.check_regions(builds, allowed, warnings) == []
    # Only the unused entry of a compared pair is reported; kr and tw were not compared.
    assert len(warnings) == 1 and "units[1].max_plus_level" in warnings[0]
    assert validate.check_regions(builds, allowed) == []  # no list given: nothing collected
    # Through the CLI: the warning goes to stderr and the exit code stays 0.
    out = tmp_path / "out"
    shutil.copytree(fixture_build, out)
    real = validate.check_regions

    def with_warning(builds, path, warnings=None):
        warnings.append("allowed.yml: units[1].max_plus_level is allowed to differ")
        return real(builds, path, warnings)

    monkeypatch.setattr(validate, "check_regions", with_warning)
    code = cli.main(["validate", "--out", str(out), "--regional-differences", str(allowed)])
    assert code == 0
    assert "warning: allowed.yml: units[1].max_plus_level" in capsys.readouterr().err


def test_first_seen_version_is_kept(reg, tmp_path):
    folder = build.SourceFolder.from_path(FIXTURE_INPUT / "0.1.0en")
    tables = build.build_region(folder, reg, {("unit", 0): "0.0.9"})
    assert tables["units"][0]["first_seen_version"] == "0.0.9"
    assert tables["units"][1]["first_seen_version"] == "0.1.0"


def _buy(values: dict[int, int]) -> list[str]:
    raw = ["0"] * 63
    raw[20] = raw[25] = raw[26] = "-1"
    for k, v in values.items():
        raw[k] = str(v)
    return raw


def _book(forms: int) -> list[str]:
    return ["1", "0", str(forms), "0", "100", "100", "100", "100"]


# Fallback when the unit has no nyankoPictureBookData.csv row: unitbuy evidence only (D-60).
@pytest.mark.parametrize("rows,buy,want", [
    (3, {}, 2),
    (3, {25: 30}, 3),
    (3, {23: 15002}, 3),
    (3, {20: 30}, 3),
    (4, {25: 30}, 3),
    (4, {25: 30, 26: 60}, 4),
    (4, {26: 60}, 2),
    (1, {25: 30}, 1),
    (2, {}, 2),
])
def test_form_count_fallback(rows, buy, want):
    assert build.form_count(rows, _buy(buy), None) == want


@pytest.mark.parametrize("rows,forms", [(3, 2), (3, 3), (4, 4), (3, 1), (1, 1)])
def test_form_count_reads_the_picture_book(rows, forms):
    # The picture book count wins over unitbuy evidence either way.
    assert build.form_count(rows, _buy({25: 30, 26: 60}), _book(forms)) == forms
    assert build.form_count(rows, _buy({}), _book(forms)) == forms


@pytest.mark.parametrize("rows,forms", [(3, 0), (4, 5), (1, -1)])
def test_form_count_out_of_range_stops_the_build(rows, forms):
    with pytest.raises(build.BuildError, match="nyankoPictureBookData"):
        build.form_count(rows, _buy({}), _book(forms))


@pytest.mark.parametrize("rows,forms,want", [(1, 2, 1), (3, 4, 3), (2, 3, 2)])
def test_stat_file_rows_bound_the_form_count(rows, forms, want):
    # D-66: en, kr and tw 15.1.0 to 15.3.0 hold units whose picture book names more forms than
    # their stat file has rows; only the forms with stats are listed.
    assert build.form_count(rows, _buy({}), _book(forms)) == want


def test_forms_beyond_the_stat_file_are_recorded(tmp_path, reg):
    import shutil
    src = tmp_path / "0.1.1jp"
    shutil.copytree(FIXTURE_INPUT / "0.1.1jp", src)
    book = src / "DataLocal" / "nyankoPictureBookData.csv"
    lines = book.read_text(encoding="utf-8").splitlines()
    lines[2] = "1,0,2,0,100,100,100,100"  # unit 2 has a 1-row stat file
    book.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert build.forms_beyond_stat_file(src / "DataLocal") == [
        {"unit_id": 2, "picture_book_forms": 2, "stat_file_rows": 1}]
    tables = build.build_region(build.SourceFolder.from_path(src), reg)
    assert [u["form_count"] for u in tables["units"] if u["unit_id"] == 2] == [1]


def test_form_count_error_names_the_unit(tmp_path, reg):
    import shutil
    src = tmp_path / "0.1.1jp"
    shutil.copytree(FIXTURE_INPUT / "0.1.1jp", src)
    book = src / "DataLocal" / "nyankoPictureBookData.csv"
    lines = book.read_text(encoding="utf-8").splitlines()
    lines[1] = "1,0,9,0,100,100,100,100"
    book.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(build.BuildError, match=r"unit_id 1 \(unit002\.csv, nyankoPictureBookData"):
        build.build_region(build.SourceFolder.from_path(src), reg)


def test_fixture_unit_without_a_picture_book_row_falls_back(fixture_build, reg):
    # The en fixture's picture book has rows for units 0 and 1 only; unit 2 has one raw row.
    units = validate.load_build(fixture_build / "en-0.1.0", reg)["units"]
    assert [u["form_count"] for u in units] == [2, 3, 1]


def test_rarity_label_follows_the_code(fixture_build, reg):
    # D-81: one label per code 0 to 5, the same in every region; any other code is empty.
    assert build.RARITY_LABELS == {0: "Normal", 1: "Special", 2: "Rare", 3: "Super Rare",
                                   4: "Uber Super Rare", 5: "Legend Rare"}
    for region_dir in sorted(p for p in fixture_build.iterdir() if p.is_dir()):
        for u in validate.load_build(region_dir, reg)["units"]:
            assert u["rarity_label"] == build.RARITY_LABELS.get(u["rarity_code"])


def test_rarity_label_leaves_fingerprints_alone():
    # Fingerprints saved before the column existed stay comparable (D-81), so the
    # changed-share gate does not count every unit row as changed after the upgrade.
    row = {"region": "en", "game_version": "1", "unit_id": 5, "rarity_code": 4, "max_level": 30}
    assert state.row_hash(dict(row, rarity_label="Uber Super Rare")) == state.row_hash(row)
    assert state.row_hash(dict(row, rarity_code=3)) != state.row_hash(row)


def test_placeholder_unit_is_left_out(fixture_build, reg):
    # unit004.csv (unit_id 3) copies unit 0's file, with extra zero cells, and has no name (D-61).
    tables = validate.load_build(fixture_build / "en-0.1.0", reg)
    assert [u["unit_id"] for u in tables["units"]] == [0, 1, 2]
    assert all(r["unit_id"] != 3 for t in ("unit_forms", "unit_form_stats", "unit_form_abilities")
               for r in tables[t])


def test_placeholder_rule():
    cat = [([100, 3], []), ([200, 3], [{"ability": "x"}])]
    assert build.is_placeholder([([100, 3], []), ([200, 3], [{"ability": "x"}])], cat, [None])
    # D-66: fewer listed forms than unit 0, each equal to unit 0's (jp 15.7.2 unit 740).
    assert build.is_placeholder([([100, 3], [])], cat, [None])
    assert not build.is_placeholder(cat + [([300, 3], [])], cat, [None])
    assert not build.is_placeholder(list(cat), cat, [None, "Name"])
    assert not build.is_placeholder([([100, 4], []), ([200, 3], [{"ability": "x"}])], cat, [])
    assert not build.is_placeholder([], cat, [])


def test_release_readme_carries_the_bcdata_credit(fixture_build, reg, tmp_path):
    entry = release.package(fixture_build / "en-0.1.0", tmp_path, reg.path,
                            ROOT / "docs" / "DATA_DICTIONARY.md")
    with zipfile.ZipFile(entry["zip_path"]) as zf:
        text = zf.read("README.txt").decode("utf-8")
    assert ("sourced from [BCData](https://git.battlecatsmodding.org/fieryhenry/BCData) which is "
            "hosted by [fieryhenry](https://codeberg.org/fieryhenry)") in text
