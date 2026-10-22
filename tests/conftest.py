"""Shared fixtures: a build of the SYNTHETIC fixture data in a temporary folder."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from bc_dataset import pipeline, registry

ROOT = Path(__file__).resolve().parent.parent
FIXTURE_INPUT = ROOT / "fixtures" / "SYNTHETIC_bcdata"


@pytest.fixture(scope="session")
def reg():
    return registry.load()


def build_fixtures(dest: Path, reg, state_dir: Path | None = None) -> Path:
    out = dest / "tables"
    if out.exists():
        shutil.rmtree(out)
    pipeline.build_all(FIXTURE_INPUT, out, reg, state_dir)
    return out


@pytest.fixture(scope="session")
def fixture_build(tmp_path_factory, reg) -> Path:
    return build_fixtures(tmp_path_factory.mktemp("fx"), reg)
