"""Layouts seen at BCData on Forgejo 2e46e56 (D-77): jp 16.0.x Map_option.csv and the StageName
field counts.

Source of every header and count below: the survey of 2026-11-30 (bc-suite-wip run 46514426956,
Forgejo 2e46e56, folders en, kr and tw 15.7.1 and jp 15.7.2 and 16.0.0 to 16.0.3), compared with
the survey of 2026-11-11 (run 43016863661, Forgejo 8644713). A survey holds column-name rows,
counts and field counts only, never game values (D-59).

Every file these tests write is SYNTHETIC: the folders are copies of fixtures/SYNTHETIC_bcdata
(made-up values), the names start with "SYNTHETIC", and only the column-name row of
Map_option.csv and the number of fields per row are taken from the surveys. None of it is game
data.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from bc_dataset import build, pipeline, rawio, survey
from tests.conftest import FIXTURE_INPUT

# Map_option.csv's first line in jp 16.0.0, 16.0.1, 16.0.2 and 16.0.3 (survey of 2026-11-30;
# every data row there has 21 cells). en, kr and tw 15.7.1 and jp 15.7.2 keep the 20-cell line.
HEADER_21 = ("stageID,星解放,裏星解放,星1倍率,星2倍率,星3倍率,星4倍率,ゲリラset,報酬リセットType,"
             "1度きり表示,表示順,インターバル,挑戦フラグ,マップ難易度,クリア後非表示,XP2倍広告,"
             "生産額倍率,統率力フラグ,ステージ全表示設定,上限拡張指定,マップ名")
HEADER_20 = HEADER_21.replace("上限拡張指定,", "")
NEW_NAME = "上限拡張指定"
SENTINEL = "7777777"  # a SYNTHETIC value that no output may contain


def _input_with(tmp_path: Path, folder: str = "0.1.1jp") -> tuple[Path, Path]:
    """A one-folder SYNTHETIC input (a copy of the fixture folder) and the folder itself."""
    root = tmp_path / "SYNTHETIC_input"
    shutil.copytree(FIXTURE_INPUT / folder, root / folder)
    manifest = json.loads((FIXTURE_INPUT / "fetch_manifest.json").read_text(encoding="utf-8"))
    manifest["folders"] = [folder]
    (root / "fetch_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return root, root / folder


def _to_21_cells(folder: Path, new_cell: str = SENTINEL, header: str = HEADER_21) -> None:
    """Rewrite the folder's 20-cell Map_option.csv as the 21-cell layout: one cell inserted
    before the map name, holding new_cell."""
    path = folder / "DataLocal" / "Map_option.csv"
    lines = path.read_text(encoding="utf-8").split("\n")
    assert lines[0] == HEADER_20
    out = [header]
    for line in lines[1:]:
        if line.strip():
            cells = line.split(",")
            line = ",".join(cells[:-1] + [new_cell] + cells[-1:])
        out.append(line)
    path.write_text("\n".join(out), encoding="utf-8")


def _csv_files(out: Path) -> dict[str, bytes]:
    return {str(p.relative_to(out)): p.read_bytes() for p in sorted(out.rglob("csv/*.csv"))}


# Map_option.csv, 21 cells (jp 16.0.x)

def test_the_21_cell_header_is_a_known_layout():
    assert HEADER_20 in rawio.MAP_OPTION_HEADERS
    assert HEADER_21 in rawio.MAP_OPTION_HEADERS
    assert len(HEADER_21.split(",")) == 21


def test_the_21_cell_layout_adds_one_name_after_every_cell_the_dataset_reads():
    old, new = HEADER_20.split(","), HEADER_21.split(",")
    assert [n for n in new if n not in old] == [NEW_NAME]
    assert new.index(NEW_NAME) == 19 and new[-1] == "マップ名"
    for name in rawio.MAP_OPTION_NAMES.values():
        assert old.index(name) == new.index(name) < new.index(NEW_NAME)


def test_the_new_cell_is_not_read_and_not_published(reg):
    """A1, A4: what 上限拡張指定 holds is UNKNOWN (OQ-35), so no column reads it."""
    assert NEW_NAME not in rawio.MAP_OPTION_NAMES.values()
    assert all(c.raw_header != NEW_NAME for c in reg.columns)
    reasons = " ".join(e.get("reason", "") for e in reg.raw["not_published"]
                       if e.get("raw_file") == "DataLocal/Map_option.csv")
    assert NEW_NAME in reasons and "OQ-35" in reasons


def test_a_21_cell_folder_builds_the_same_tables_and_never_publishes_the_new_cell(tmp_path, reg):
    """The same SYNTHETIC values under the 20- and 21-cell layouts give byte-identical CSVs,
    _columns included (the star cells are 3 to 6 in both); the new cell's value appears nowhere."""
    base_in, _ = _input_with(tmp_path / "a")
    new_in, new_folder = _input_with(tmp_path / "b")
    _to_21_cells(new_folder)
    pipeline.build_all(base_in, tmp_path / "a" / "out", reg, None)
    pipeline.build_all(new_in, tmp_path / "b" / "out", reg, None)
    want = _csv_files(tmp_path / "a" / "out")
    got = _csv_files(tmp_path / "b" / "out")
    assert want and got == want
    for path in (tmp_path / "b" / "out").rglob("*"):
        if path.suffix in (".csv", ".json"):
            text = path.read_text(encoding="utf-8")
            assert SENTINEL not in text and NEW_NAME not in text, path


def test_a_20_cell_row_under_the_21_cell_header_stops_the_build(tmp_path, reg):
    _, folder = _input_with(tmp_path)
    path = folder / "DataLocal" / "Map_option.csv"
    lines = path.read_text(encoding="utf-8").split("\n")
    path.write_text("\n".join([HEADER_21] + lines[1:]), encoding="utf-8")
    with pytest.raises(rawio.RawFormatError, match="header names 21"):
        build.stage_map_rows(folder / "DataLocal", reg,
                             [{"stage_family": "RS", "map_index": 0, "stage_index": 0}])


@pytest.mark.parametrize("header", [
    HEADER_21.replace(NEW_NAME, "SYNTHETIC_unseen_name"),
    HEADER_20.replace("星1倍率", f"{NEW_NAME},星1倍率"),  # the same names, another order
    HEADER_21.replace("マップ名", "SYNTHETIC_unseen_name,マップ名"),  # a 22-cell line
])
def test_any_other_new_layout_still_stops_the_build(tmp_path, reg, header):
    """Fail closed: only the layouts read and recorded are accepted."""
    _, folder = _input_with(tmp_path)
    _to_21_cells(folder, header=header)
    with pytest.raises(rawio.RawFormatError, match="not a known layout"):
        build.build_region(build.SourceFolder.from_path(folder), reg, {})


# StageName files

# Fields per row (end marker included) of the StageName files whose set of counts changed between
# the two surveys. RND and RR in en, kr and tw: the rows lost their empty trailing fields (rows
# ending with the delimiter: RND 9 to 0, RR 17 (en) to 0) and match jp's files. RPR_ja: 1 row to
# 5 rows; RPR is not a published family (OQ-32) and its name file is not read.
SURVEY_FIELDS = {
    "RND en 15.6.1": {7: 26, 15: 3, 19: 4, 21: 2},
    "RND en 15.7.1": {2: 1, 5: 1, 7: 34, 9: 1},
    "RR en 15.6.1": {2: 32, 18: 17},
    "RR kr 15.6.1": {2: 32, 3: 4, 18: 13},
    "RR en 15.7.1": {2: 50},
    "RPR ja 16.0.x": {4: 1, 16: 3, 31: 1},
}
# Stage files per family at 2e46e56: RND 217 in 37 maps (en, kr, tw 15.7.1), RR 50 in 50 maps.
STAGE_FILES_2E46E56 = {"RND en 15.7.1": (217, 37), "RR en 15.7.1": (50, 50)}


def _rows(fields: dict[int, int]) -> list[int]:
    return [n for n, count in sorted(fields.items()) for _ in range(count)]


def _name_file(path: Path, rows: list[list[str]], sep: str = "|") -> Path:
    path.write_text("\n".join(sep.join(r) for r in rows), encoding="utf-8")
    return path


def _new_style(fields: list[int]) -> list[list[str]]:
    """One SYNTHETIC name per stage, then the end marker: fields - 1 stages."""
    return [[f"SYNTHETIC m{m} s{s}" for s in range(n - 1)] + [rawio.STAGE_NAME_END]
            for m, n in enumerate(fields)]


@pytest.mark.parametrize("key", sorted(STAGE_FILES_2E46E56))
def test_the_2e46e56_rnd_and_rr_counts_are_one_name_per_stage(tmp_path, key):
    """In the survey's counts, fields minus the end marker add up to the family's stage files
    and the rows to its maps; the reader gives exactly that many names."""
    fields = _rows(SURVEY_FIELDS[key])
    stage_files, maps = STAGE_FILES_2E46E56[key]
    assert sum(n - 1 for n in fields) == stage_files and len(fields) == maps
    names = rawio.stage_names(_name_file(tmp_path / "StageName_SYNTHETIC_en.csv",
                                         _new_style(fields)))
    assert len(names) == stage_files


@pytest.mark.parametrize("old_key", ["RND en 15.6.1", "RR en 15.6.1", "RR kr 15.6.1"])
def test_empty_fields_after_the_end_marker_do_not_change_the_names(tmp_path, old_key):
    """The 8644713 en, kr and tw rows had empty fields after the end marker (a trailing
    delimiter); the 2e46e56 rows do not. Both read the same names at the same positions."""
    widths = _rows(SURVEY_FIELDS[old_key])
    stages = [min(n - 1, 6) for n in widths]  # SYNTHETIC stage counts, at most the row allows
    new = _new_style([s + 1 for s in stages])
    old = [row + [""] * (n - len(row)) for row, n in zip(new, widths, strict=True)]
    assert sorted({len(r) for r in old}) == sorted(SURVEY_FIELDS[old_key])
    assert rawio.stage_names(_name_file(tmp_path / "old.csv", old)) == \
        rawio.stage_names(_name_file(tmp_path / "new.csv", new))


def test_more_end_markers_than_lines_stops_the_build(tmp_path):
    rows = [["SYNTHETIC a", rawio.STAGE_NAME_END, "SYNTHETIC b", rawio.STAGE_NAME_END]]
    with pytest.raises(rawio.RawFormatError, match="2 end markers"):
        rawio.stage_names(_name_file(tmp_path / "StageName_RS_en.csv", rows))


@pytest.mark.parametrize("rows", [
    [["SYNTHETIC a", rawio.STAGE_NAME_END], ["SYNTHETIC b", rawio.STAGE_NAME_END, "", ""]],
    [["SYNTHETIC a"], ["SYNTHETIC b", rawio.STAGE_NAME_END]],  # a line without a marker (RH)
    [["SYNTHETIC a", rawio.STAGE_NAME_END, rawio.STAGE_NAME_END]],
    [["SYNTHETIC a", rawio.STAGE_NAME_END], [], ["SYNTHETIC b", rawio.STAGE_NAME_END]],
])
def test_the_guard_is_the_survey_statistic(tmp_path, rows):
    """The reader refuses a file exactly when the survey would count more end markers than rows,
    which no surveyed file of a published family has (D-77)."""
    path = _name_file(tmp_path / "StageName_RS_en.csv", rows)
    stats = survey.Stats()
    markers = survey._name_file(stats, path)
    refused = markers > stats.data_rows
    if refused:
        with pytest.raises(rawio.RawFormatError):
            rawio.stage_names(path)
    else:
        rawio.stage_names(path)


def test_rpr_names_and_stages_stay_out_of_the_tables(tmp_path, reg):
    """jp 16.0.x has 78 stageRPR files and a StageName_RPR_ja.csv of 4-, 16- and 31-field rows.
    RPR is not a published family (OQ-32): SYNTHETIC files in that shape change no table."""
    base_in, _ = _input_with(tmp_path / "a")
    new_in, folder = _input_with(tmp_path / "b")
    _name_file(folder / "resLocal" / "StageName_RPR_ja.csv",
               _new_style(_rows(SURVEY_FIELDS["RPR ja 16.0.x"])), sep=",")
    stage = (folder / "DataLocal" / "stageRS000_00.csv").read_bytes()
    for m, n in enumerate(_rows(SURVEY_FIELDS["RPR ja 16.0.x"])):
        for s in range(n - 1):
            (folder / "DataLocal" / f"stageRPR{m:03d}_{s:02d}.csv").write_bytes(stage)
    assert len(list((folder / "DataLocal").glob("stageRPR*.csv"))) == 78
    pipeline.build_all(base_in, tmp_path / "a" / "out", reg, None)
    pipeline.build_all(new_in, tmp_path / "b" / "out", reg, None)
    assert _csv_files(tmp_path / "b" / "out") == _csv_files(tmp_path / "a" / "out")
