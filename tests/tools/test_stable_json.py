import json

import pytest

from tools import stable_json


def test_sorted_keys_indent_and_trailing_newline():
    text = stable_json.dumps({"b": 1, "a": {"d": [1, 2], "c": "x"}})
    assert text == (
        '{\n  "a": {\n    "c": "x",\n    "d": [\n      1,\n      2\n    ]\n  },\n  "b": 1\n}\n'
    )


def test_same_data_in_any_key_order_gives_identical_bytes():
    one = stable_json.dumps({"x": 1.5, "y": [True, None], "z": "é"})
    two = stable_json.dumps({"z": "é", "y": [True, None], "x": 1.5})
    assert one == two
    assert "é" in one  # UTF-8, not \u escapes


def test_float_rules():
    assert stable_json.dumps_line({"v": -0.0}) == '{"v":0.0}\n'
    assert stable_json.dumps_line({"v": 0.1 + 0.2}, ndigits=6) == '{"v":0.3}\n'
    with pytest.raises(ValueError, match="NaN"):
        stable_json.dumps({"v": float("nan")})
    with pytest.raises(ValueError):
        stable_json.dumps({"v": float("inf")})


def test_rejects_non_string_keys_and_unknown_types():
    with pytest.raises(TypeError, match="keys must be strings"):
        stable_json.dumps({1: "a"})
    with pytest.raises(TypeError, match="set"):
        stable_json.dumps({"a": {1, 2}})


def test_write_if_changed_only_touches_file_when_content_differs(tmp_path):
    target = tmp_path / "out" / "data.json"
    assert stable_json.write_if_changed(target, {"a": 1}) is True
    first_mtime = target.stat().st_mtime_ns
    assert stable_json.write_if_changed(target, {"a": 1}) is False
    assert target.stat().st_mtime_ns == first_mtime
    assert stable_json.write_if_changed(target, {"a": 2}) is True
    assert json.loads(target.read_text("utf-8")) == {"a": 2}
    assert list(target.parent.iterdir()) == [target]  # no temp files left behind


def test_jsonl_round_trip(tmp_path):
    target = tmp_path / "rows.jsonl"
    rows = [{"b": 2, "a": 1}, {"a": 3}]
    assert stable_json.write_jsonl_if_changed(target, rows)
    assert target.read_text("utf-8") == '{"a":1,"b":2}\n{"a":3}\n'
    assert stable_json.canonical_text(target) == target.read_text("utf-8")


def test_cli_check_catches_non_canonical_file(tmp_path, capsys):
    good = tmp_path / "good.json"
    bad = tmp_path / "bad.json"
    good.write_text(stable_json.dumps({"a": 1}), encoding="utf-8")
    bad.write_text('{"b": 1, "a": 2}', encoding="utf-8")  # planted defect: unsorted, no newline
    assert stable_json.main(["--check", str(good)]) == 0
    assert stable_json.main(["--check", str(good), str(bad)]) == 1
    assert "not canonical" in capsys.readouterr().err
    assert stable_json.main(["--write", str(bad)]) == 0
    assert stable_json.main(["--check", str(bad)]) == 0


def test_cli_reports_unreadable_file(tmp_path, capsys):
    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    assert stable_json.main(["--check", str(broken)]) == 2
    assert "what to do" in capsys.readouterr().err
