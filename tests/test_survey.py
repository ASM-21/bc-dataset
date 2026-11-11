"""`bc-dataset survey` on the SYNTHETIC fixtures: structure facts only, deterministic."""

from __future__ import annotations

import json
import re
import shutil

import jsonschema

from bc_dataset import cli, survey
from tests.conftest import FIXTURE_INPUT, ROOT

SCHEMA = json.loads((ROOT / "schemas" / "survey.schema.json").read_text(encoding="utf-8"))


def test_survey_is_deterministic(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert cli.main(["survey", "--input", str(FIXTURE_INPUT), "--out", str(a)]) == 0
    assert cli.main(["survey", "--input", str(FIXTURE_INPUT), "--out", str(b)]) == 0
    assert a.read_bytes() == b.read_bytes()
    jsonschema.validate(json.loads(a.read_text(encoding="utf-8")), SCHEMA)


def test_structure_facts():
    doc = survey.survey_input(FIXTURE_INPUT)
    assert list(doc["folders"]) == ["0.1.0en", "0.1.1jp"]
    en = doc["folders"]["0.1.0en"]
    assert en["region"] == "en" and en["game_version"] == "0.1.0"
    files = en["files"]
    units = files["DataLocal/unitNNN.csv"]
    assert units["files"] == 4
    assert units["numbers"] == {"min": 1, "max": 4, "missing": []}
    assert units["rows_per_file"] == {"1": 1, "3": 3}
    t_unit = files["DataLocal/t_unit.csv"]
    assert t_unit["header"]["lines"] == 2 and "text" not in t_unit["header"]
    assert t_unit["data_rows"] == 3
    assert files["DataLocal/Map_option.csv"]["header"]["text"][0].startswith("SYNTHETIC header")
    assert files["DataLocal/stageRS<map>_<stage>.csv"]["files"] == 2
    assert files["DataLocal/stageRS<map>_<stage>.csv"]["lines_after_end_of_spawns"] >= 1
    assert files["DataLocal/stage*.csv, not read"]["files_by_prefix"] == {"DM": 1}
    assert files["resLocal/Unit_Explanation<N>_en.csv"]["delimiter_per_file"] == {"|": 3}
    jp = doc["folders"]["0.1.1jp"]["files"]
    assert jp["resLocal/Unit_Explanation<N>_ja.csv"]["delimiter_per_file"] == {",": 3}


def test_no_data_values_leak():
    text = survey.to_json(survey.survey_input(FIXTURE_INPUT))
    # The fixture's sentinel value and its made-up names never appear.
    assert "7777777" not in text
    doc = json.loads(text)
    for folder in doc["folders"].values():
        for key, desc in folder["files"].items():
            headers = desc.get("header", {}).get("text", [])
            if headers:
                assert key in {"DataLocal/Map_option.csv", "DataLocal/Stage_option.csv",
                               "DataLocal/Charagroup.csv"}
    names = []
    for path in FIXTURE_INPUT.glob("*/resLocal/*"):
        for line in path.read_text(encoding="utf-8").splitlines():
            names += [p for p in re.split(r"[|,\t]", line) if len(p) > 3 and not p.isdigit()]
    assert names
    assert not [n for n in names if n in text]


def test_quirks_are_seen(tmp_path):
    src = tmp_path / "in"
    shutil.copytree(FIXTURE_INPUT, src)
    unit = src / "0.1.0en" / "DataLocal" / "unit001.csv"
    unit.write_bytes(b"\xef\xbb\xbf" + unit.read_bytes().replace(b"\n", b"\r\n") + b"\r\n\r\n")
    files = survey.survey_input(src)["folders"]["0.1.0en"]["files"]
    quirks = files["DataLocal/unitNNN.csv"]["quirks"]
    assert quirks["encoding"] == {"utf8": 3, "utf8_bom": 1}
    assert quirks["line_ends"].get("crlf") == 1
    assert quirks["blank_lines_trailing"] == 2
