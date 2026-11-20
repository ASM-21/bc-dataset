"""The source commit and fetch day quoted in the docs follow the current build (audit 4, A4-m1).

The scheduled build rewrites claim markers and commits the README, so a commit or date written
as plain text would go stale on the next build while the tables moved on.
"""

from __future__ import annotations

import importlib.util
import json

import pytest

from tests.conftest import ROOT


def _producers():
    spec = importlib.util.spec_from_file_location("_claims_dataset_test", ROOT / "claims" /
                                                  "dataset.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_source_commit_and_day_come_from_the_build():
    module = _producers()
    latest = json.loads((ROOT / "LATEST.json").read_text(encoding="utf-8"))
    commits = {r["source_commit"] for r in latest["regions"].values()}
    assert module.source_commit() == next(iter(commits))[:7]
    assert len(module.retrieved_date()) == 10 and module.retrieved_date()[4] == "-"


def test_regions_built_from_different_commits_fail(monkeypatch):
    module = _producers()
    regions = {"en": {"source_commit": "a" * 40}, "jp": {"source_commit": "b" * 40}}
    monkeypatch.setattr(module, "_latest", lambda: {"regions": regions})
    with pytest.raises(ValueError, match="disagree"):
        module.source_commit()


@pytest.mark.parametrize("doc", ["README.md", "docs/FAQ.md", "docs/ACCURACY.md"])
def test_docs_quote_the_commit_only_inside_a_marker(doc):
    module = _producers()
    commit = module.source_commit()
    text = (ROOT / doc).read_text(encoding="utf-8")
    marked = text.count(f"<!-- claim:source-commit -->{commit}<!-- /claim -->")
    assert marked >= 1 and text.count(commit) == marked
