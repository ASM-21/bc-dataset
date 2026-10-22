"""Golden-case harness.

Real cases live in tests/golden/ (none yet: every check is a human task in
docs/HUMAN_VERIFICATION.md). Each one is compared with the committed samples
when its row is in them, and must match. The harness itself is tested on a
SYNTHETIC case against the fixture build.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bc_dataset import golden, validate

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "tests" / "golden"
SAMPLES = ROOT / "samples"


def _sample_tables(region: str) -> tuple[str, dict[str, list[dict]]]:
    tables = {}
    version = ""
    for path in (SAMPLES / region).glob("*.json"):
        payload = json.loads(path.read_text(encoding="utf-8"))
        tables[payload["table"]] = payload["rows"]
        version = payload["game_version"]
    return version, tables


CASES = golden.load_cases(GOLDEN)


@pytest.mark.parametrize("path,case", CASES or [pytest.param(None, None, marks=pytest.mark.skip(
    reason="no golden cases recorded yet; see docs/HUMAN_VERIFICATION.md"))])
def test_golden_case_against_samples(path, case):
    version, tables = _sample_tables(case["region"])
    result = golden.check_case(path, case, case["region"], version, tables)
    not_sampled = result.outcome == "fail" and result.detail.startswith("0 rows")
    if result.outcome == "skip" or not_sampled:
        pytest.skip(f"{path.name}: {result.detail} (row not in samples; check with a full build)")
    assert result.outcome == "pass", result.detail


def test_harness_on_synthetic_case(fixture_build, reg, tmp_path):
    tables = validate.load_build(fixture_build / "en-0.1.0", reg)
    case = {"schema_version": "1.0.0", "observed_by": "SYNTHETIC", "observed_on": "2026-01-01",
            "kind": "in-game", "evidence": "SYNTHETIC", "region": "en", "game_version": "0.1.0",
            "table": "unit_form_stats", "key": {"unit_id": 0, "form": 0}, "column": "hp",
            "expected": 1000}
    p = tmp_path / "SYNTHETIC_case.yml"
    assert golden.check_case(p, case, "en", "0.1.0", tables).outcome == "pass"
    assert golden.check_case(p, dict(case, expected=999), "en", "0.1.0", tables).outcome == "fail"
    assert golden.check_case(p, case, "en", "0.2.0", tables).outcome == "skip"
    assert golden.check_case(p, case, "jp", "0.1.0", tables).outcome == "skip"
