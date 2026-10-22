"""Golden cases: human observations that published values must match.

A golden case is a YAML file in tests/golden/ (schema: schemas/golden_case.schema.json)
recording one value a person saw in the game or on a wiki page revision. It is
the only way a column becomes verified-in-game (CLAUDE.md A3, S4).

check_case() compares a case with a table. A case whose game version differs
from the build is reported as "skip", since values can change between versions.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class Result:
    path: str
    outcome: str  # pass, fail or skip
    detail: str


def load_cases(folder: Path) -> list[tuple[Path, dict[str, Any]]]:
    if not folder.is_dir():
        return []
    return [(p, yaml.safe_load(p.read_text(encoding="utf-8")))
            for p in sorted(folder.glob("*.yml"))]


def check_case(path: Path, case: dict[str, Any], region: str, game_version: str,
               tables: dict[str, list[dict[str, Any]]]) -> Result:
    if case["region"] != region:
        return Result(path.name, "skip", f"case is for region {case['region']}")
    if case["game_version"] != game_version:
        return Result(path.name, "skip",
                      f"case is for {case['game_version']}, build is {game_version}")
    rows = [r for r in tables.get(case["table"], [])
            if all(r.get(k) == v for k, v in case["key"].items())]
    if len(rows) != 1:
        return Result(path.name, "fail", f"{len(rows)} rows match key {case['key']}")
    got = rows[0].get(case["column"])
    if got != case["expected"]:
        return Result(path.name, "fail",
                      f"{case['table']}.{case['column']} is {got!r}, observed {case['expected']!r}")
    return Result(path.name, "pass", "matches")
