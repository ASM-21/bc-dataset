"""stages and stage_spawns from the SYNTHETIC fixtures (plumbing, not game facts).

Expected values were worked out by hand from fixtures/SYNTHETIC_bcdata/0.1.0en
(see its README).
"""

from __future__ import annotations

import pytest

from bc_dataset import build, rawio, validate
from tests.conftest import FIXTURE_INPUT


@pytest.fixture(scope="module")
def en(fixture_build, reg):
    return validate.load_build(fixture_build / "en-0.1.0", reg)


def lines(en, stage_id):
    return [r for r in en["stage_spawns"] if r["stage_id"] == stage_id]


def test_stage_id_rule():
    assert build.stage_id("RS", 0, 0) == "RS-000-00"
    assert build.stage_id("RNA", 12, 3) == "RNA-012-03"


def test_three_digit_stage_numbers_are_read(tmp_path):
    """Audit 2, A2-M1: stageL000_100.csv and up were silently left out of `stages`."""
    for name in ("stageL000_99.csv", "stageL000_100.csv", "stageL000_112.csv",
                 "stageNormal0_0_Z.csv", "stageW04_00.csv", "stageDM000_00.csv"):
        (tmp_path / name).write_text("0\n", encoding="utf-8")
    assert list(rawio.stage_files(tmp_path)) == [("L", 0, 99), ("L", 0, 100), ("L", 0, 112)]
    assert build.stage_id("L", 0, 100) == "L-000-100"
    import re

    from bc_dataset.schemagen import STAGE_ID_PATTERN
    assert re.match(STAGE_ID_PATTERN, "L-000-100") and re.match(STAGE_ID_PATTERN, "RS-000-00")
    assert not re.match(STAGE_ID_PATTERN, "RS-000-0")


def test_unexpected_stage_file_name_fails(tmp_path):
    """A published family's file that does not fit the name pattern stops the build."""
    (tmp_path / "stageRS000_00_Z.csv").write_text("0\n", encoding="utf-8")
    with pytest.raises(rawio.RawFormatError, match="stageRS000_00_Z.csv"):
        rawio.stage_files(tmp_path)


def test_only_published_families(en):
    assert [s["stage_id"] for s in en["stages"]] == ["RS-000-00", "RS-000-01"]
    assert "DM" not in rawio.STAGE_FAMILIES


def test_stage_line(en):
    s = en["stages"][0]
    assert (s["stage_family"], s["map_index"], s["stage_index"]) == ("RS", 0, 0)
    assert (s["stage_width"], s["enemy_base_hp"], s["max_enemies"]) == (3000, 50000, 10)
    assert s["enemy_base_enemy_id"] == 2
    assert s["time_limit_min"] == 0
    timed = en["stages"][1]
    assert timed["enemy_base_enemy_id"] is None
    assert timed["time_limit_min"] == 2


def test_spawn_lines_stop_at_the_zero_line(en):
    assert len(lines(en, "RS-000-00")) == 6


def test_spawn_values(en):
    first, swapped, flagged, base, atk0, short = lines(en, "RS-000-00")
    assert (first["enemy_id"], first["spawn_count"], first["first_spawn_frames"],
            first["respawn_min_frames"], first["respawn_max_frames"]) == (0, 0, 20, 60, 120)
    assert first["magnification_hp_pct"] == first["magnification_atk_pct"] == 200
    # swap rule: trigger 150 with magnification 100 outside a timed stage
    assert swapped["base_hp_trigger"] == 100
    assert swapped["magnification_hp_pct"] == 150
    assert (swapped["layer_front"], swapped["layer_back"], swapped["boss_code"]) == (1, 8, 1)
    assert flagged["first_spawn_after_trigger"] is True
    assert flagged["first_spawn_frames"] == 100
    assert (flagged["magnification_hp_pct"], flagged["magnification_atk_pct"]) == (300, 250)
    assert flagged["cat_deaths_trigger"] == 5
    assert flagged["boss_code"] == 2
    assert flagged["base_hp_trigger"] == 80
    assert base["is_enemy_base"] is True and base["base_hp_trigger"] == 0
    assert atk0["magnification_atk_pct"] == atk0["magnification_hp_pct"] == 100
    assert short["magnification_hp_pct"] == 100
    assert not any(r["is_enemy_base"] for r in (first, swapped, flagged, atk0, short))


def test_timed_stage_is_not_swapped(en):
    (only,) = lines(en, "RS-000-01")
    assert only["base_hp_trigger"] == 500
    assert only["magnification_hp_pct"] == 100


def test_stage_names(en):
    got = {r["stage_id"]: r["name"] for r in en["names"] if r["entity_type"] == "stage"}
    assert got == {"RS-000-00": "SYNTHETIC Stage A", "RS-000-01": "SYNTHETIC Stage B"}


def test_stage_name_lines_keep_their_position(tmp_path):
    path = tmp_path / "StageName_RS_en.csv"
    path.write_text("A|＠\n\nC|D|＠\n", encoding="utf-8")
    assert rawio.stage_names(path) == {(0, 0): "A", (2, 0): "C", (2, 1): "D"}


def test_raw_format_error_names_the_file(tmp_path, reg):
    """Audit m5: a bad cell names the raw file it came from."""
    import shutil

    from bc_dataset.build import SourceFolder, build_region
    src = tmp_path / "0.1.0en"
    shutil.copytree(FIXTURE_INPUT / "0.1.0en", src)
    path = src / "DataLocal" / "stageRS000_01.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("2,1,0,0,0,500", "2,x,0,0,0,500"),
                    encoding="utf-8")
    with pytest.raises(rawio.RawFormatError, match="stageRS000_01.csv"):
        build_region(SourceFolder.from_path(src), reg)
    unit = src / "DataLocal" / "unit002.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("2,x,", "2,1,"), encoding="utf-8")
    text = unit.read_text(encoding="utf-8")
    unit.write_text("abc" + text[text.index(","):], encoding="utf-8")
    with pytest.raises(rawio.RawFormatError, match="unit002.csv"):
        build_region(SourceFolder.from_path(src), reg)


def test_jp_stage_names_use_commas(fixture_build, reg):
    jp = validate.load_build(fixture_build / "jp-0.1.1", reg)
    got = {r["stage_id"]: r["name"] for r in jp["names"] if r["entity_type"] == "stage"}
    assert got == {"RS-000-00": "SYNTHETIC ステージA", "RS-000-01": "SYNTHETIC ステージB"}


def test_rows_without_name_are_counted(en):
    """Audit 2 A2-m1: the state records unnamed units, enemies and stages."""
    from bc_dataset import state
    counts = state.rows_without_name(en)
    assert counts["stages"] == 0  # both SYNTHETIC stages have names
    named_enemies = {r["enemy_id"] for r in en["names"] if r["entity_type"] == "enemy"}
    assert counts["enemies"] == len([r for r in en["enemies"]
                                     if r["enemy_id"] not in named_enemies])
    without = dict(en, names=[r for r in en["names"] if r["entity_type"] != "stage"])
    assert state.rows_without_name(without)["stages"] == len(en["stages"])
