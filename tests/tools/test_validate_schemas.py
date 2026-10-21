import json

from tools import validate_schemas

SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "https://example.invalid/SYNTHETIC_row.schema.json",
    "title": "SYNTHETIC row",
    "type": "object",
    "required": ["schema_version", "SYNTHETIC_items"],
    "additionalProperties": False,
    "properties": {
        "schema_version": {"type": "string"},
        "SYNTHETIC_items": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["SYNTHETIC_count"],
                "properties": {"SYNTHETIC_count": {"type": "integer", "minimum": 0}},
            },
        },
    },
}


def setup(tmp_path, mapping: str, files: dict[str, str], schema=SCHEMA):
    (tmp_path / "schemas").mkdir()
    (tmp_path / "schemas" / "SYNTHETIC_row.schema.json").write_text(json.dumps(schema), "utf-8")
    (tmp_path / "schemas" / "MAP.yml").write_text(mapping, "utf-8")
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")


def run(tmp_path):
    return validate_schemas.main(["--root", str(tmp_path)])


MAP = '"out/*.json": schemas/SYNTHETIC_row.schema.json\n' \
      '"out/*.jsonl": schemas/SYNTHETIC_row.schema.json\n' \
      '"out/*.yml": schemas/SYNTHETIC_row.schema.json\n'


def test_valid_json_jsonl_and_yaml_pass(tmp_path, capsys):
    good = {"schema_version": "1.0.0", "SYNTHETIC_items": [{"SYNTHETIC_count": 2}]}
    setup(tmp_path, MAP, {
        "out/a.json": json.dumps(good),
        "out/b.jsonl": json.dumps(good) + "\n\n" + json.dumps(good) + "\n",
        "out/c.yml": "schema_version: '1.0.0'\nSYNTHETIC_items:\n  - SYNTHETIC_count: 0\n",
    })
    assert run(tmp_path) == 0
    assert "3 data file(s)" in capsys.readouterr().out


def test_violation_names_file_path_and_rule(tmp_path, capsys):
    # Planted defect: a negative count deep inside the document.
    bad = {"schema_version": "1.0.0",
           "SYNTHETIC_items": [{"SYNTHETIC_count": 1}, {"SYNTHETIC_count": -5}]}
    setup(tmp_path, MAP, {"out/a.json": json.dumps(bad)})
    assert run(tmp_path) == 1
    err = capsys.readouterr().err
    assert "out/a.json: at $.SYNTHETIC_items[1].SYNTHETIC_count: rule 'minimum' broken" in err


def test_jsonl_violation_names_line(tmp_path, capsys):
    good = {"schema_version": "1.0.0", "SYNTHETIC_items": []}
    setup(tmp_path, MAP, {"out/b.jsonl": json.dumps(good) + "\n" + json.dumps({"x": 1}) + "\n"})
    assert run(tmp_path) == 1
    err = capsys.readouterr().err
    assert "out/b.jsonl:2: at $: rule 'required' broken" in err
    assert "out/b.jsonl:2: at $: rule 'additionalProperties' broken" in err


def test_yaml_dates_stay_strings(tmp_path):
    schema = json.loads(json.dumps(SCHEMA))
    schema["properties"]["schema_version"] = {"type": "string"}
    setup(tmp_path, MAP, {"out/c.yml": "schema_version: 2026-01-01\nSYNTHETIC_items: []\n"},
          schema=schema)
    assert run(tmp_path) == 0


def test_schema_without_draft_or_schema_version_fails(tmp_path, capsys):
    schema = {"type": "object", "properties": {"a": {"type": "string"}}}
    setup(tmp_path, "", {}, schema=schema)
    assert run(tmp_path) == 1
    err = capsys.readouterr().err
    assert "rule '$schema' broken" in err
    assert "schema_version" in err


def test_invalid_schema_fails(tmp_path, capsys):
    schema = dict(SCHEMA, type="not-a-type")
    setup(tmp_path, "", {}, schema=schema)
    assert run(tmp_path) == 1
    assert "not a valid schema" in capsys.readouterr().err


def test_map_pointing_to_missing_schema_is_setup_error(tmp_path):
    setup(tmp_path, '"out/*.json": schemas/missing.schema.json\n', {})
    assert run(tmp_path) == 2


def test_unparseable_data_fails(tmp_path, capsys):
    setup(tmp_path, MAP, {"out/a.json": "{nope"})
    assert run(tmp_path) == 1
    assert "cannot be parsed" in capsys.readouterr().err


def test_empty_map_passes_with_note(tmp_path, capsys):
    setup(tmp_path, "# nothing yet\n", {})
    assert run(tmp_path) == 0
    assert "maps no data files" in capsys.readouterr().out
