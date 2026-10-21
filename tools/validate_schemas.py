"""Validate data files against JSON Schemas (Draft 2020-12).

schemas/MAP.yml maps glob patterns of data files (relative to the repo root,
"**" allowed) to schema files:

    "out/*.json": schemas/out.schema.json
    "data/**/*.jsonl": schemas/row.schema.json

Supported data formats: .json, .jsonl (one record per line, each validated on
its own), .yml and .yaml. YAML timestamps stay strings, as in JSON.

Every schemas/*.schema.json is also checked on its own: it must declare
"$schema": "https://json-schema.org/draft/2020-12/schema", be a valid schema,
and have a "schema_version" property (suite contract). Schemas may reference
each other by "$id".

Examples:
  python tools/validate_schemas.py
  python tools/validate_schemas.py --map schemas/MAP.yml

Exit codes: 0 all valid, 1 a data file or schema breaks a rule, 2 setup error
(missing MAP.yml entry target, unreadable file, unsupported format).
"""

from __future__ import annotations

import argparse
import glob
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

ROOT = Path(__file__).resolve().parent.parent
DRAFT_URI = "https://json-schema.org/draft/2020-12/schema"
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class SetupError(Exception):
    pass


class _StringTimestampLoader(yaml.SafeLoader):
    """SafeLoader that leaves timestamps as strings, matching JSON semantics."""


_StringTimestampLoader.yaml_implicit_resolvers = {
    key: [(tag, rx) for tag, rx in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def load_yaml(text: str) -> Any:
    return yaml.load(text, Loader=_StringTimestampLoader)  # noqa: S506 (safe subclass)


def json_path(parts) -> str:
    out = "$"
    for part in parts:
        if isinstance(part, int):
            out += f"[{part}]"
        elif _IDENT.match(str(part)):
            out += f".{part}"
        else:
            out += f"[{json.dumps(str(part))}]"
    return out


def rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def load_schemas(root: Path) -> tuple[dict[Path, dict], Registry, list[str]]:
    problems: list[str] = []
    schemas: dict[Path, dict] = {}
    resources = []
    for path in sorted((root / "schemas").glob("*.schema.json")):
        try:
            schema = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            problems.append(f"{rel(path, root)}: not valid JSON: {exc}")
            continue
        if not isinstance(schema, dict):
            problems.append(f"{rel(path, root)}: a schema must be a JSON object")
            continue
        if schema.get("$schema") != DRAFT_URI:
            problems.append(f"{rel(path, root)}: rule '$schema' broken: must be {DRAFT_URI!r}")
        try:
            Draft202012Validator.check_schema(schema)
        except SchemaError as exc:
            problems.append(
                f"{rel(path, root)}: at {json_path(exc.path)}: not a valid schema: {exc.message}"
            )
            continue
        if "schema_version" not in schema.get("properties", {}):
            problems.append(
                f"{rel(path, root)}: rule 'schema_version' broken: every schema needs a "
                "schema_version property (suite contract)"
            )
        schemas[path.resolve()] = schema
        if "$id" in schema:
            resources.append((schema["$id"], Resource.from_contents(schema, DRAFT202012)))
    return schemas, Registry().with_resources(resources), problems


def load_map(map_path: Path) -> dict[str, str]:
    if not map_path.is_file():
        raise SetupError(f"{map_path} does not exist; create it (it may be empty)")
    data = load_yaml(map_path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in data.items()
    ):
        raise SetupError(f"{map_path}: must map glob pattern strings to schema path strings")
    return data


def load_records(path: Path) -> list[tuple[int | None, Any]]:
    text = path.read_text(encoding="utf-8")
    suffix = path.suffix.lower()
    if suffix == ".json":
        return [(None, json.loads(text))]
    if suffix in (".jsonl", ".ndjson"):
        return [(n, json.loads(line)) for n, line in enumerate(text.splitlines(), 1)
                if line.strip()]
    if suffix in (".yml", ".yaml"):
        return [(None, load_yaml(text))]
    raise SetupError(f"{path}: unsupported data format {suffix!r} (use .json, .jsonl or .yml)")


def validate(root: Path, map_path: Path) -> int:
    schemas, registry, problems = load_schemas(root)
    mapping = load_map(map_path)
    checked = 0
    if not mapping:
        print(f"note: {rel(map_path, root)} maps no data files; only schemas were checked")
    for pattern, schema_rel in mapping.items():
        schema_path = (root / schema_rel).resolve()
        if schema_path not in schemas:
            if not schema_path.is_file():
                raise SetupError(f"{rel(map_path, root)}: {pattern!r} points to missing "
                                 f"schema {schema_rel!r}")
            continue  # schema exists but has problems already reported
        validator = Draft202012Validator(schemas[schema_path], registry=registry,
                                         format_checker=FormatChecker())
        matches = sorted(glob.glob(pattern, root_dir=root, recursive=True))
        if not matches:
            print(f"warning: pattern {pattern!r} matches no files", file=sys.stderr)
        for match in matches:
            data_path = root / match
            if not data_path.is_file():
                continue
            checked += 1
            try:
                records = load_records(data_path)
            except (ValueError, yaml.YAMLError) as exc:
                problems.append(f"{match}: cannot be parsed: {exc}")
                continue
            for line, record in records:
                where = f"{match}:{line}" if line is not None else match
                errors = sorted(validator.iter_errors(record), key=lambda e: list(e.path))
                for error in errors:
                    problems.append(
                        f"{where}: at {json_path(error.absolute_path)}: rule "
                        f"'{error.validator}' broken: {error.message}"
                    )
    if problems:
        for problem in problems:
            print(f"FAIL {problem}", file=sys.stderr)
        print(f"validate_schemas: {len(problems)} problem(s). What to do: fix the data or the "
              "schema named on each line.", file=sys.stderr)
        return 1
    print(f"validate_schemas: ok ({len(schemas)} schema(s), {checked} data file(s))")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate data files against the JSON Schemas listed in schemas/MAP.yml.",
        epilog=(
            "examples:\n"
            "  python tools/validate_schemas.py\n"
            "  python tools/validate_schemas.py --map schemas/MAP.yml\n"
            "exit codes: 0 valid, 1 rule broken, 2 setup error"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--map", type=Path, default=None, help="path to MAP.yml")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    map_path = args.map if args.map else root / "schemas" / "MAP.yml"
    if not map_path.is_absolute():
        map_path = root / map_path
    try:
        return validate(root, map_path)
    except (SetupError, OSError, yaml.YAMLError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        print("what to do: fix schemas/MAP.yml or the file named above, then rerun.",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
