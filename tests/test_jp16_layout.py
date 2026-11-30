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

from bc_dataset import build, pipeline, rawio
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
