"""Second Stage 2 increment: stage families, star levels, stage restrictions, unit groups and
enemy abilities (decisions D-43 to D-50).

Registry and file-level checks. Values are checked on the SYNTHETIC fixtures in
tests/test_build_fixtures.py and against battlecatsinfo by `bc-dataset crosscheck`.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from bc_dataset import rawio
from bc_dataset.registry import stage_families
from bc_dataset.tables import ENEMY_ABILITY_PARAMS, TABLE_BY_NAME, column_order, nullable_columns

ROOT = Path(__file__).resolve().parent.parent
NEW_TABLES = ("stage_families", "stage_maps", "stage_restrictions", "unit_groups",
              "unit_group_members", "enemy_abilities")


def test_every_published_family_has_one_entry(reg):
    fams = stage_families(reg)
    assert set(fams) == set(rawio.STAGE_FAMILIES)
    categories = [e["battlecatsinfo_category"] for e in fams.values()]
    assert len(categories) == len(set(categories))
    assert all(e["label_en"] and e["label_ja"] for e in fams.values())


def test_only_linked_families_have_a_collection(reg):
    """D-44, D-67: the link holds for these ten families (RND from the live data); the rest stay
    UNKNOWN."""
    linked = {f for f, e in stage_families(reg).items() if e["map_option_collection"] is not None}
    assert linked == {"EX", "RA", "RB", "RC", "RN", "RNA", "RND", "RR", "RS", "RSR"}


def test_new_tables_take_every_column_from_the_registry(reg):
    for name in NEW_TABLES:
        cols = column_order(reg, name)
        assert set(TABLE_BY_NAME[name].primary_key) <= set(cols)
        assert nullable_columns(name) <= set(cols)


def test_enemy_ability_params_are_table_columns(reg):
    cols = set(column_order(reg, "enemy_abilities"))
    assert set(ENEMY_ABILITY_PARAMS) <= cols
    for ab in reg.enemy_abilities:
        assert set(ab.params) <= set(ENEMY_ABILITY_PARAMS), ab.ability


def test_enemy_abilities_follow_bcu_and_battlecatsinfo(reg):
    """Every enemy ability cites a BCU line and battlecatsinfo's value comparison (D-47).

    The comparison is a consistency check only, so the label is single-source (D-53).
    """
    for ab in reg.enemy_abilities:
        sources = {s["source"] for s in ab.sources}
        assert {"bcu", "battlecatsinfo_xcheck"} <= sources, ab.ability
        assert ab.label == "single-source", ab.ability


def test_star_level_columns_cite_the_older_bcu_layout(reg):
    """D-45: the files at ce139aac use the Map_option layout BCU read before b0eeed9."""
    for name in ("star_count", "star_1_magnification_pct", "star_4_magnification_pct"):
        paths = [s["path"] for s in reg.column("stage_maps", name).sources]
        assert any("c84cc611f623643dd58351291a0b856ef28a3ac7" in p for p in paths), name


def test_map_numbers_are_not_published(reg):
    """D-33 stands: the game's numeric map number is read, never published."""
    data = yaml.safe_load((ROOT / "registry" / "columns.yml").read_text(encoding="utf-8"))
    blocked = {(n["raw_file"], i) for n in data["not_published"] for i in n["raw_indices"]}
    assert ("DataLocal/Stage_option.csv", 0) in blocked
    assert ("DataLocal/Map_option.csv", 0) in blocked
    for name in NEW_TABLES:
        assert not any("map_option" in c or c == "map_id" for c in column_order(reg, name))


# --- Values on the SYNTHETIC fixtures (fixtures/SYNTHETIC_bcdata/README.md) ---------------

def _en(fixture_build, reg):
    from bc_dataset import validate
    return validate.load_build(fixture_build / "en-0.1.0", reg)


def test_stage_families_rows(fixture_build, reg):
    rows = _en(fixture_build, reg)["stage_families"]
    assert [(r["stage_family"], r["label_en"]) for r in rows] == [("RS", "Special Stages")]


def test_stage_maps_rows(fixture_build, reg):
    rows = _en(fixture_build, reg)["stage_maps"]
    assert len(rows) == 1
    r = rows[0]
    assert (r["stage_family"], r["map_index"], r["star_count"]) == ("RS", 0, 3)
    assert [r[f"star_{k}_magnification_pct"] for k in (1, 2, 3, 4)] == [100, 150, 200, None]


def test_stage_restrictions_rows(fixture_build, reg):
    rows = _en(fixture_build, reg)["stage_restrictions"]
    got = {(r["stage_id"], r["rule_index"]): r for r in rows}
    assert sorted(got) == [("RS-000-00", 0), ("RS-000-00", 2), ("RS-000-01", 0),
                           ("RS-000-01", 1)]
    wide = got[("RS-000-01", 0)]
    assert (wide["applies_to_whole_map"], wide["star_level"], wide["rarity_mask"],
            wide["deploy_limit"], wide["unit_group_id"]) == (True, None, 6, None, None)
    one = got[("RS-000-01", 1)]
    assert (one["applies_to_whole_map"], one["star_level"], one["deploy_limit"],
            one["first_row_only"], one["cost_min"], one["cost_max"], one["unit_group_id"],
            one["rarity_mask"]) == (False, 3, 10, True, 300, 4000, 1, None)
    assert got[("RS-000-00", 2)]["star_level"] == 1
    assert got[("RS-000-00", 2)]["unit_group_id"] == 2


def test_unit_groups_rows(fixture_build, reg):
    t = _en(fixture_build, reg)
    assert [(r["unit_group_id"], r["list_type"]) for r in t["unit_groups"]] == [
        (1, "deny"), (2, "allow")]
    assert [(r["unit_group_id"], r["unit_id"]) for r in t["unit_group_members"]] == [
        (1, 0), (1, 2), (2, 1)]


def test_enemy_abilities_rows(fixture_build, reg):
    t = _en(fixture_build, reg)
    got = {(r["enemy_id"], r["ability"]): r for r in t["enemy_abilities"]}
    assert sorted(got) == sorted([
        (0, "knockback"), (0, "freeze"),
        (1, "weaken"), (1, "mini_wave"), (1, "wave_immune"), (1, "burrow"), (1, "revive"),
        (2, "barrier"), (2, "warp"), (2, "surge"), (2, "explosion"), (2, "kamikaze"),
        (2, "aku_shield"), (2, "counter_surge"), (2, "explosion_immune")])
    assert got[(0, "freeze")]["duration_frames"] == 60
    weaken = got[(1, "weaken")]
    assert (weaken["chance_pct"], weaken["duration_frames"], weaken["value_pct"]) == (100, 90, 50)
    assert got[(1, "mini_wave")]["level"] == 2
    assert (got[(1, "burrow")]["count"], got[(1, "burrow")]["distance"]) == (-1, 250)
    assert (got[(1, "revive")]["count"], got[(1, "revive")]["duration_frames"],
            got[(1, "revive")]["value_pct"]) == (1, 300, 50)
    assert got[(2, "barrier")]["hit_points"] == 5000
    warp = got[(2, "warp")]
    assert (warp["distance_min"], warp["distance_max"], warp["duration_frames"]) == (250, 250, 30)
    surge = got[(2, "surge")]
    assert (surge["chance_pct"], surge["distance_min"], surge["distance_width"],
            surge["level"]) == (50, 100, 200, 2)
    assert (got[(2, "aku_shield")]["hit_points"], got[(2, "aku_shield")]["value_pct"]) == (
        10000, 50)
    assert got[(2, "explosion")]["distance_width"] == 100
    assert got[(0, "knockback")]["level"] is None
    stars = {r["enemy_id"]: r["star_code"] for r in t["enemies"]}
    assert stars == {0: 0, 1: 1, 2: 3}


def test_rules_of_other_collections_are_counted_not_published(reg):
    from bc_dataset import build
    from tests.conftest import FIXTURE_INPUT
    folder = FIXTURE_INPUT / "0.1.0en" / "DataLocal"
    stages = [{"stage_family": "RS", "map_index": 0, "stage_index": 0},
              {"stage_family": "RS", "map_index": 0, "stage_index": 1}]
    rows, coverage = build.stage_restriction_rows(folder, reg, stages)
    assert coverage == {"rules": 4, "rules_linked": 3, "rules_not_linked_by_collection": {"3": 1}}
    assert len(rows) == 4


def test_a_rule_for_a_missing_stage_fails_the_build(tmp_path, reg):
    import shutil

    import pytest

    from bc_dataset import build
    from tests.conftest import FIXTURE_INPUT
    data = tmp_path / "DataLocal"
    shutil.copytree(FIXTURE_INPUT / "0.1.0en" / "DataLocal", data)
    with (data / "Stage_option.csv").open("a", encoding="utf-8") as handle:
        handle.write("1000,-1,7,0,0,0,0,0,0,\n")
    stages = [{"stage_family": "RS", "map_index": 0, "stage_index": s} for s in (0, 1)]
    with pytest.raises(build.BuildError, match="stage 7"):
        build.stage_restriction_rows(data, reg, stages)


def test_a_rule_naming_an_unknown_group_type_fails(tmp_path, reg):
    import shutil

    import pytest

    from bc_dataset import build
    from tests.conftest import FIXTURE_INPUT
    src = tmp_path / "0.1.0en"
    shutil.copytree(FIXTURE_INPUT / "0.1.0en", src)
    with (src / "DataLocal" / "Stage_option.csv").open("a", encoding="utf-8") as handle:
        handle.write("1000,-1,-1,0,0,0,0,0,3,\n")
    with pytest.raises(build.BuildError, match="OQ-29"):
        build.build_region(build.SourceFolder.from_path(src), reg)


def _map_option_copy(tmp_path, header: str | None, shift: bool):
    import shutil

    from tests.conftest import FIXTURE_INPUT
    data = tmp_path / "DataLocal"
    shutil.copytree(FIXTURE_INPUT / "0.1.0en" / "DataLocal", data)
    path = data / "Map_option.csv"
    lines = path.read_text(encoding="utf-8").split("\n")
    out = [header if header is not None else lines[0]]
    for line in lines[1:]:
        cells = line.split(",")
        out.append(",".join(cells[:2] + ["0"] + cells[2:]) if shift and line.strip() else line)
    path.write_text("\n".join(out), encoding="utf-8")
    return data


STAGES = [{"stage_family": "RS", "map_index": 0, "stage_index": 0}]


def test_a_shifted_map_option_line_under_the_old_header_fails(tmp_path, reg):
    """Audit 3 A3-M2: a line with one more cell than its header used to build with every
    star_1_magnification_pct read from the wrong cell. Now the row does not fit its header."""
    import pytest

    from bc_dataset import build, rawio
    data = _map_option_copy(tmp_path, None, shift=True)
    with pytest.raises(rawio.RawFormatError, match="header names 17"):
        build.stage_map_rows(data, reg, STAGES)


def test_an_unknown_map_option_header_fails(tmp_path, reg):
    import pytest

    from bc_dataset import build, rawio
    header = rawio.MAP_OPTION_HEADERS[0].replace("星1倍率", "SYNTHETIC_new_column,星1倍率")
    data = _map_option_copy(tmp_path, header, shift=True)
    with pytest.raises(rawio.RawFormatError, match="not a known layout"):
        build.stage_map_rows(data, reg, STAGES)


def test_every_known_map_option_layout_reads_the_same_stars(tmp_path, reg):
    """D-63, D-77: the 18- to 21-cell layouts put 裏星解放 at cell 2; stars are read by name."""
    from bc_dataset import build, rawio
    want = build.stage_map_rows(_map_option_copy(tmp_path / "a", None, False), reg, STAGES)
    assert want[0]["star_count"] == 3 and want[0]["star_3_magnification_pct"] == 200
    for i, header in enumerate(rawio.MAP_OPTION_HEADERS[1:]):
        extra = len(header.split(",")) - 18  # cells after 生産額倍率, before マップ名
        data = _map_option_copy(tmp_path / f"h{i}", header, shift=True)
        path = data / "Map_option.csv"
        lines = path.read_text(encoding="utf-8").split("\n")
        fixed = [lines[0]] + [",".join(line.split(",")[:-1] + ["0"] * extra +
                                       line.split(",")[-1:]) if line.strip() else line
                              for line in lines[1:]]
        path.write_text("\n".join(fixed), encoding="utf-8")
        assert build.stage_map_rows(data, reg, STAGES) == want, header


def test_registry_star_indices_name_the_old_header(reg):
    """The registry's raw_index for the star columns is the 17-cell layout's cell (D-45, D-63),
    and raw_index_by_layout gives the cell of raw_header in every known layout (D-69)."""
    from bc_dataset import rawio
    names = rawio.MAP_OPTION_HEADERS[0].split(",")
    layouts = {str(len(h.split(","))): h.split(",") for h in rawio.MAP_OPTION_HEADERS}
    assert set(layouts) == {"17", "18", "19", "20", "21"}
    for key, header in rawio.MAP_OPTION_NAMES.items():
        if key == "map_number":
            continue
        name = "star_count" if key == "star_count" else f"{key}_magnification_pct"
        col = reg.column("stage_maps", name)
        assert col.raw_header == header  # the name the reader uses
        assert col.raw_index == names.index(header)
        assert col.raw_index_by_layout == {n: cells.index(header) for n, cells in layouts.items()}
    star_1 = reg.column("stage_maps", "star_1_magnification_pct").raw_index_by_layout
    assert star_1 == {"17": 2, "18": 3, "19": 3, "20": 3, "21": 3}


def _with_map_option_header(tmp_path, header: str):
    import shutil

    from tests.conftest import FIXTURE_INPUT
    shutil.copytree(FIXTURE_INPUT / "0.1.0en", tmp_path, dirs_exist_ok=True)
    path = tmp_path / "DataLocal" / "Map_option.csv"
    lines = path.read_text(encoding="utf-8").split("\n")
    path.write_text("\n".join([header] + lines[1:]), encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("cells", [17, 18, 19, 20, 21])
def test_columns_table_gives_the_cell_of_the_layout_it_read(tmp_path, reg, cells):
    """A4-m6, D-69: _columns gives each star column's cell in the layout the build read (cell 3
    for star 1 from 15.1.0 on, cell 2 in the 17-cell layout) and its header name."""
    from bc_dataset import build, output, rawio
    header = next(h for h in rawio.MAP_OPTION_HEADERS if len(h.split(",")) == cells)
    folder = _with_map_option_header(tmp_path, header)
    rows = {(r["table"], r["name"]): r
            for r in output.columns_rows(reg, build.header_cells(folder, reg))}
    shift = 0 if cells == 17 else 1
    assert rows[("stage_maps", "star_count")]["raw_index"] == 1
    assert rows[("stage_maps", "star_count")]["raw_header"] == "星解放"
    for k in range(1, 5):
        row = rows[("stage_maps", f"star_{k}_magnification_pct")]
        assert row["raw_header"] == f"星{k}倍率"
        assert row["raw_index"] == 1 + k + shift == header.split(",").index(f"星{k}倍率")
    # Columns of files without a header row carry no raw_header and keep the registry's index.
    hp = rows[("unit_form_stats", "hp")]
    assert hp["raw_header"] is None and hp["raw_index"] == reg.column("unit_form_stats",
                                                                      "hp").raw_index
    assert rows[("stage_restrictions", "rarity_mask")]["raw_header"] == "レア度制限"
    assert rows[("unit_group_members", "unit_id")]["raw_header"] == "chara_id"


def test_fixture_builds_write_their_own_layout_into_columns(tmp_path, reg):
    """The en fixture has the 17-cell Map_option.csv and jp the 20-cell one (D-69)."""
    import csv

    from bc_dataset import pipeline
    from tests.conftest import FIXTURE_INPUT
    pipeline.build_all(FIXTURE_INPUT, tmp_path, reg, None)
    got = {}
    for region_dir in sorted(tmp_path.iterdir()):
        with (region_dir / "csv" / "_columns.csv").open(encoding="utf-8") as handle:
            for r in csv.DictReader(handle):
                if r["table"] == "stage_maps" and r["name"] == "star_1_magnification_pct":
                    got[region_dir.name] = (r["raw_index"], r["raw_header"])
    assert got == {"en-0.1.0": ("2", "星1倍率"), "jp-0.1.1": ("3", "星1倍率")}


def test_columns_table_needs_the_header_cells(reg):
    from bc_dataset import output
    with pytest.raises(ValueError, match="header cell"):
        output.columns_rows(reg, {})


@pytest.mark.parametrize("name,header", [
    ("Stage_option.csv", "//mapID,新しい列,対応★,stageID,レア度制限,出撃制限数,スロット編成数制限,"
                         "生産コスト制限条件下限,上限,groupID"),
    ("Stage_option.csv", "//mapID,対応★,stageID,出撃制限数,スロット編成数制限,"
                         "生産コスト制限条件下限,上限,groupID"),
    ("Charagroup.csv", "//group_id,group_type,text_id,chara_id"),
])
def test_a_moved_option_file_cell_stops_the_build(tmp_path, reg, name, header):
    """D-69: Stage_option.csv and Charagroup.csv are read by raw_index, so a header that moves or
    drops a published cell stops the build instead of being read silently (as A3-M2 was)."""
    import shutil

    from bc_dataset import build, pipeline, rawio
    from tests.conftest import FIXTURE_INPUT
    src = tmp_path / "in"
    shutil.copytree(FIXTURE_INPUT, src)
    path = src / "0.1.0en" / "DataLocal" / name
    lines = path.read_text(encoding="utf-8").split("\n")
    path.write_text("\n".join([header] + lines[1:]), encoding="utf-8")
    with pytest.raises(rawio.RawFormatError, match=name):
        build.header_cells(src / "0.1.0en", reg)
    with pytest.raises(rawio.RawFormatError, match=name):
        pipeline.build_all(src, tmp_path / "out", reg, None)


def test_a_mislabelled_restriction_column_is_caught(tmp_path, reg):
    """Spec section 10: swapping two registry indices must fail a value test."""
    import dataclasses

    from bc_dataset import build
    from tests.conftest import FIXTURE_INPUT
    cols = list(reg.columns)
    for i, c in enumerate(cols):
        if c.table == "stage_restrictions" and c.name == "cost_min":
            cols[i] = dataclasses.replace(c, raw_index=7)
        if c.table == "stage_restrictions" and c.name == "cost_max":
            cols[i] = dataclasses.replace(c, raw_index=6)
    bad = dataclasses.replace(reg, columns=tuple(cols))
    stages = [{"stage_family": "RS", "map_index": 0, "stage_index": s} for s in (0, 1)]
    rows, _ = build.stage_restriction_rows(FIXTURE_INPUT / "0.1.0en" / "DataLocal", bad, stages)
    one = next(r for r in rows if r["rule_index"] == 1)
    assert (one["cost_min"], one["cost_max"]) != (300, 4000)


# --- Evidence from battlecatsinfo (registry/checks/, written by `bc-dataset crosscheck`) ------

def _checks(name: str) -> list[dict]:
    path = ROOT / "registry" / "checks" / name
    return yaml.safe_load(path.read_text(encoding="utf-8"))["results"]


def test_recorded_links_match_the_committed_evidence(reg):
    """registry/stage_families.yml holds exactly the links the map_links rule found (D-44)."""
    recorded = {f: e["map_option_collection"] for f, e in stage_families(reg).items()}
    for result in _checks("battlecatsinfo_stage_crosscheck.yml"):
        found = {f: v["link"] for f, v in result["map_links"].items()}
        assert found == recorded, result["region"]


def test_keys_that_rest_on_the_map_link_are_single_source(reg):
    """Audit 3 A3-M1: the family-to-map-number link is single-source (D-44), so the columns
    that place a rule or a star list on a family's map cannot be labelled higher."""
    for table, name in (("stage_restrictions", "stage_id"), ("stage_maps", "stage_family"),
                        ("stage_maps", "map_index")):
        col = reg.column(table, name)
        assert col.verification == "single-source", (table, name)
        assert col.label == "single-source", (table, name)


def test_recorded_categories_match_the_pairing(reg):
    fams = stage_families(reg)
    for result in _checks("battlecatsinfo_stage_crosscheck.yml"):
        for family, pairing in result["family_pairing"].items():
            assert pairing["battlecatsinfo_category"] == fams[family]["battlecatsinfo_category"]


def test_cross_checked_enemy_abilities_are_backed_by_values(reg):
    """Consistency check (D-53): each enemy ability agrees with battlecatsinfo on 99% or more."""
    for result in _checks("battlecatsinfo_crosscheck.yml"):
        ea = result["enemy_abilities"]
        for ab in reg.enemy_abilities:
            assert ea["presence"][ab.ability]["agreement_pct"] >= 99.0, ab.ability
            if ab.ability in ea["parameters"]:
                assert ea["parameters"][ab.ability]["agreement_pct"] >= 99.0, ab.ability
        assert ea["enemies"]["star_code"]["agreement_pct"] >= 99.0


def test_cross_checked_stage_option_columns_are_backed_by_values(reg):
    for result in _checks("battlecatsinfo_stage_crosscheck.yml"):
        for col in ("star_level", "applies_to_whole_map", "rarity_mask", "deploy_limit",
                    "first_row_only", "cost_min", "cost_max", "unit_group_id"):
            assert result["stage_restrictions"][col]["agreement_pct"] >= 99.0, col
        for col, value in result["map_stars"].items():
            assert value["agreement_pct"] >= 99.0, col
        assert result["unit_groups"]["list_type"]["agreement_pct"] >= 99.0


def test_battlecatsinfo_ability_parsing():
    from bc_dataset import crosscheck
    assert crosscheck._bci_abilities("3&|13@100!4|4&10") == {3: None, 13: [100, 4], 4: 10}
    assert crosscheck._bci_abilities("") == {}
    rule = crosscheck._bci_rule([2, -1, 6, 0, 1, 0, 4000, 3])
    assert (rule["star_level"], rule["applies_to_whole_map"], rule["rarity_mask"],
            rule["deploy_limit"], rule["first_row_only"], rule["cost_max"],
            rule["unit_group_id"]) == (3, True, 6, None, True, 4000, 3)


def test_every_enemy_ability_is_compared(reg):
    from bc_dataset import crosscheck
    keys = {a.ability for a in reg.enemy_abilities}
    assert keys == set(crosscheck.BCI_ENEMY_ABILITIES) | set(crosscheck.BCI_ENEMY_IMMUNITY_BITS)


def test_map_link_rule_on_synthetic_maps(tmp_path):
    """The link rule finds RS -> 1 on the fixture files and a SYNTHETIC battlecatsinfo map row."""
    from bc_dataset import crosscheck
    from tests.conftest import FIXTURE_INPUT
    bci = tmp_path / "SYNTHETIC_bci"
    bci.mkdir()
    rules = "-1,-1,6,0,0,0,0,0|2,1,0,10,1,300,4000,1|0,0,0,0,0,0,0,2"
    (bci / "map.tsv").write_text("id\tstars\tlimit\nrs\t100,150,200\t" + rules + "\n",
                                 encoding="utf-8")
    links = crosscheck.map_links(FIXTURE_INPUT / "0.1.0en" / "DataLocal", bci,
                                 {"RS": {"battlecatsinfo_category": 1}}, {"RS": {0}})
    assert links["RS"]["link"] == 1
    assert links["RS"]["candidates"][0] == {"collection": 1, "maps_equal": 1,
                                            "maps_informative": 1}
    (bci / "map.tsv").write_text("id\tstars\tlimit\nrs\t\t\n", encoding="utf-8")
    links = crosscheck.map_links(FIXTURE_INPUT / "0.1.0en" / "DataLocal", bci,
                                 {"RS": {"battlecatsinfo_category": 1}}, {"RS": {0}})
    assert links["RS"]["link"] is None


# --- Gates (src/bc_dataset/validate.py) ------------------------------------------------------

def test_key_gate_catches_broken_links(fixture_build, reg):
    import copy

    from bc_dataset import validate
    good = _en(fixture_build, reg)
    assert validate.check_keys(good, "en") == []
    for table, column, value in (("stage_restrictions", "stage_id", "RS-000-09"),
                                 ("stage_restrictions", "unit_group_id", 99),
                                 ("unit_group_members", "unit_id", 999),
                                 ("enemy_abilities", "enemy_id", 999),
                                 ("stage_maps", "map_index", 5),
                                 ("stage_families", "stage_family", "RX")):
        bad = copy.deepcopy(good)
        bad[table][0][column] = value
        assert validate.check_keys(bad, "en"), (table, column)


def test_empty_group_is_not_a_broken_link(fixture_build, reg):
    from bc_dataset import validate
    tables = _en(fixture_build, reg)
    assert any(r["unit_group_id"] is None for r in tables["stage_restrictions"])
    assert validate.check_keys(tables, "en") == []
