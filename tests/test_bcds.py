"""bcds.py: download, hash check, cache and load, using a local fixture release."""

from __future__ import annotations

import pytest

import bcds
from bc_dataset import pipeline, release
from tests.conftest import ROOT


@pytest.fixture()
def fixture_latest(fixture_build, reg, tmp_path):
    entries = pipeline.release_all(fixture_build, tmp_path / "dist", reg.path,
                                   ROOT / "docs" / "DATA_DICTIONARY.md")
    doc = release.latest_json(entries, published=False)
    for e in entries:
        doc["regions"][e["region"]]["asset_url"] = f"file://{e['zip_path']}"
    return doc


def test_load_rows(fixture_latest, tmp_path):
    rows = bcds.load("units", region="en", latest_doc=fixture_latest, cache=tmp_path / "c")
    assert [r["unit_id"] for r in rows] == ["0", "1", "2"]
    assert (tmp_path / "c" / "bc-dataset-en-0.1.0.zip").is_file()


def test_load_pandas(fixture_latest, tmp_path):
    df = bcds.load("unit_form_stats", region="en", as_pandas=True, latest_doc=fixture_latest,
                   cache=tmp_path / "c")
    assert int(df.loc[(df.unit_id == 0) & (df.form == 0), "hp"].iloc[0]) == 1000


def test_hash_mismatch(fixture_latest, tmp_path):
    fixture_latest["regions"]["en"]["asset_sha256"] = "0" * 64
    with pytest.raises(bcds.HashMismatch):
        bcds.load("units", latest_doc=fixture_latest, cache=tmp_path / "c")


def test_not_published(tmp_path):
    doc = {"regions": {"en": {"asset_url": None, "asset_name": "x.zip", "asset_sha256": "0"}}}
    with pytest.raises(bcds.NotPublished):
        bcds.load("units", latest_doc=doc, cache=tmp_path)


def test_refuses_plain_http():
    with pytest.raises(ValueError):
        bcds._get("http://example.org/x")


def test_helper_is_short():
    assert len((ROOT / "bcds.py").read_text().splitlines()) < 100
