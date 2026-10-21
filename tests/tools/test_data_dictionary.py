import copy
import json

from tools import data_dictionary

SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "SYNTHETIC rows",
    "description": "Synthetic schema for plumbing tests.",
    "type": "object",
    "required": ["schema_version"],
    "properties": {
        "schema_version": {
            "type": "string", "description": "Schema version.", "x-unit": None,
            "examples": ["1.0.0"],
        },
        "SYNTHETIC_rows": {
            "type": "array", "description": "Rows.", "x-unit": None, "examples": [[]],
            "items": {
                "type": "object",
                "properties": {
                    "SYNTHETIC_duration_sec": {
                        "type": ["number", "null"], "description": "A | duration.",
                        "x-unit": "sec", "examples": [1.5],
                    },
                },
            },
        },
    },
}


def setup(tmp_path, schema):
    (tmp_path / "schemas").mkdir()
    (tmp_path / "schemas" / "SYNTHETIC_rows.schema.json").write_text(json.dumps(schema), "utf-8")


def run(tmp_path, *args):
    return data_dictionary.main([*args, "--root", str(tmp_path)])


def test_generates_table_with_nested_nullable_and_units(tmp_path):
    setup(tmp_path, SCHEMA)
    assert run(tmp_path) == 0
    text = (tmp_path / "docs" / "DATA_DICTIONARY.md").read_text("utf-8")
    assert "## SYNTHETIC rows" in text
    assert "| `schema_version` | string | yes | no | none | Schema version. | `\"1.0.0\"` |" in text
    row = ("| `SYNTHETIC_rows[].SYNTHETIC_duration_sec` | number or null | no | yes | sec | "
           "A \\| duration. | `1.5` |")
    assert row in text
    assert run(tmp_path, "--check") == 0


def test_output_is_deterministic(tmp_path):
    setup(tmp_path, SCHEMA)
    run(tmp_path)
    first = (tmp_path / "docs" / "DATA_DICTIONARY.md").read_bytes()
    run(tmp_path)
    assert (tmp_path / "docs" / "DATA_DICTIONARY.md").read_bytes() == first


def test_missing_field_description_fails_and_lists_offenders(tmp_path, capsys):
    # Planted defect: a nested field without description and without x-unit.
    schema = copy.deepcopy(SCHEMA)
    nested = schema["properties"]["SYNTHETIC_rows"]["items"]["properties"]
    del nested["SYNTHETIC_duration_sec"]["description"]
    del nested["SYNTHETIC_duration_sec"]["x-unit"]
    setup(tmp_path, schema)
    assert run(tmp_path) == 1
    err = capsys.readouterr().err
    assert "SYNTHETIC_rows[].SYNTHETIC_duration_sec: missing description" in err
    assert "SYNTHETIC_rows[].SYNTHETIC_duration_sec: missing x-unit" in err
    assert not (tmp_path / "docs" / "DATA_DICTIONARY.md").exists()


def test_missing_examples_and_bad_unit_type(tmp_path, capsys):
    schema = copy.deepcopy(SCHEMA)
    schema["properties"]["schema_version"]["examples"] = []
    schema["properties"]["schema_version"]["x-unit"] = 5
    del schema["title"]
    setup(tmp_path, schema)
    assert run(tmp_path) == 1
    err = capsys.readouterr().err
    assert "schema_version: missing examples" in err
    assert "x-unit must be a string or null" in err
    assert "top level: missing title" in err


def test_check_detects_stale_file(tmp_path, capsys):
    setup(tmp_path, SCHEMA)
    run(tmp_path)
    schema = copy.deepcopy(SCHEMA)
    schema["properties"]["schema_version"]["description"] = "Changed."
    (tmp_path / "schemas" / "SYNTHETIC_rows.schema.json").write_text(json.dumps(schema), "utf-8")
    assert run(tmp_path, "--check") == 1
    assert "out of date" in capsys.readouterr().err


def test_defs_and_anyof_are_walked(tmp_path, capsys):
    schema = copy.deepcopy(SCHEMA)
    schema["$defs"] = {"Thing": {"type": "object", "properties": {"SYNTHETIC_x": {}}}}
    schema["properties"]["SYNTHETIC_choice"] = {
        "description": "Either.", "x-unit": None, "examples": [None],
        "anyOf": [{"type": "null"}, {"type": "object", "properties": {"SYNTHETIC_y": {}}}],
    }
    setup(tmp_path, schema)
    assert run(tmp_path) == 1
    err = capsys.readouterr().err
    assert "$defs.Thing.SYNTHETIC_x: missing description" in err
    assert "SYNTHETIC_choice.SYNTHETIC_y: missing description" in err


def test_no_schemas(tmp_path):
    (tmp_path / "schemas").mkdir()
    assert run(tmp_path) == 0
    assert "No schemas yet." in (tmp_path / "docs" / "DATA_DICTIONARY.md").read_text("utf-8")
