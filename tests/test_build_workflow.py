"""The launch path of .github/workflows/build.yml (D-72, D-74, D-75; audit 5).

GitHub Actions cannot run here, so these tests read the workflow file: the daily schedule, the
order of the steps, the conditions that keep packaging, publishing and committing behind the
gates and the launch check, and the git version check, which is run with a stand-in `git`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess

import pytest
import yaml

from tests.conftest import ROOT

WORKFLOW = ROOT / ".github" / "workflows" / "build.yml"


@pytest.fixture(scope="module")
def wf():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _steps(wf):
    return wf["jobs"]["build"]["steps"]


def _index(steps, needle):
    found = [i for i, s in enumerate(steps) if needle in s.get("name", "")]
    assert len(found) == 1, f"one step named like {needle!r} expected, found {len(found)}"
    return found[0]


def test_scheduled_once_a_day(wf):
    """D-75: one scheduled run a day; bc-changes takes the second Forgejo read of the day."""
    on = wf.get("on", wf.get(True))
    assert on["schedule"] == [{"cron": "41 5 * * *"}]


def test_forgejo_is_read_only_after_the_git_check_and_by_git(wf):
    steps = _steps(wf)
    git_check = _index(steps, "git 2.44 or later")
    upstream = _index(steps, "Has BCData on Forgejo moved?")
    fetch = _index(steps, "Fetch the newest version")
    assert git_check < upstream < fetch
    assert "upstream --source forgejo" in steps[upstream]["run"]
    assert "fetch --source forgejo" in steps[fetch]["run"]
    assert steps[fetch]["if"] == "steps.upstream.outputs.changed == 'true' || inputs.force"
    text = WORKFLOW.read_text(encoding="utf-8")
    for web in ("curl ", "wget ", "/api/v1", "/raw/", "/archive/"):
        assert web not in text


def test_the_launch_check_comes_before_packaging_publishing_and_the_commit(wf):
    steps = _steps(wf)
    validate = _index(steps, "Validate (sanity gates)")
    match = _index(steps, "Launch check")
    later = [_index(steps, n) for n in ("Package release assets", "Publish releases",
                                        "Update samples, state and claims",
                                        "Commit only if something changed")]
    assert validate < match < min(later)
    step = steps[match]
    assert step["if"] == "steps.validate.outcome == 'success' && inputs.require_same_tables"
    assert "match-tables --out build/tables --reference data/handover" in step["run"]
    # A failed step stops every later step only while none of them asks to run anyway.
    for s in steps[match + 1:]:
        cond = str(s.get("if", ""))
        assert "always()" not in cond and "cancelled()" not in cond
        if "failure()" in cond:
            assert s["name"].startswith("Report failures")


def test_publishing_needs_the_variable_and_the_first_release_needs_the_launch_check(wf):
    """D-3, D-72: nothing is published while BC_DATASET_PUBLISH is unset, and until one release
    exists only a run with require_same_tables publishes (audit 5)."""
    steps = _steps(wf)
    published = _index(steps, "Has any release been published?")
    package = _index(steps, "Package release assets")
    publish = _index(steps, "Publish releases")
    held = _index(steps, "Publishing held back")
    assert published < package  # packaging rewrites LATEST.json
    assert steps[published]["id"] == "published"
    cond = steps[publish]["if"]
    assert "vars.BC_DATASET_PUBLISH == 'true'" in cond
    assert "(inputs.require_same_tables || steps.published.outputs.before == 'true')" in cond
    assert "!inputs.require_same_tables" in steps[held]["if"]
    for i, s in enumerate(steps):
        run = s.get("run", "")
        if i != publish:
            assert "gh release" not in run and "--published" not in run


@pytest.mark.skipif(shutil.which("jq") is None, reason="jq is not installed")
def test_the_published_check_reads_latest_json(wf, tmp_path):
    steps = _steps(wf)
    run = steps[_index(steps, "Has any release been published?")]["run"]
    latest = json.loads((ROOT / "LATEST.json").read_text(encoding="utf-8"))

    def before(doc):
        (tmp_path / "LATEST.json").write_text(json.dumps(doc), encoding="utf-8")
        out = tmp_path / "out.txt"
        out.unlink(missing_ok=True)  # the step appends to GITHUB_OUTPUT
        subprocess.run(["bash", "-eo", "pipefail", "-c", run], cwd=tmp_path, check=True,
                       env={**os.environ, "GITHUB_OUTPUT": str(out)})
        return out.read_text(encoding="utf-8").strip()

    # Check both answers on copies, whatever LATEST.json says now (the launch run publishes).
    for entry in latest["regions"].values():
        entry["published"] = False
    assert before(latest) == "before=false"
    latest["regions"]["en"]["published"] = True
    assert before(latest) == "before=true"


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash is not installed")
@pytest.mark.parametrize("line,code", [
    ("git version 2.44.0", 0),
    ("git version 2.47.1", 0),
    ("git version 3.0.0", 0),
    ("git version 2.43.0", 1),
    ("git version 1.9.5", 1),
    ("git version x.y", 1),
    ("", 1),
])
def test_git_version_check(wf, tmp_path, line, code):
    """D-74: git older than 2.44 stops the job, and so does a version line it cannot read."""
    steps = _steps(wf)
    run = steps[_index(steps, "git 2.44 or later")]["run"]
    fake = tmp_path / "git"
    fake.write_text(f"#!/bin/sh\nprintf '%s\\n' '{line}'\n", encoding="utf-8")
    fake.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"}
    result = subprocess.run(["bash", "-eo", "pipefail", "-c", run], env=env,
                            capture_output=True, text=True)
    assert result.returncode == code, result.stderr


def test_until_the_first_release_only_the_launch_run_commits(wf):
    """D-78: a scheduled run before the first release builds and validates the newest version but
    commits nothing, so the D-72 launch run can still build the handed-over commit (D-77)."""
    steps = _steps(wf)
    published = _index(steps, "Has any release been published?")
    held = _index(steps, "Committing held back")
    gate = "(inputs.require_same_tables || steps.published.outputs.before == 'true')"
    for name in ("Update samples, state and claims", "Commit only if something changed"):
        i = _index(steps, name)
        assert published < held < i
        assert gate in steps[i]["if"]
        assert steps[i]["if"].startswith("steps.validate.outcome == 'success'")
    cond = steps[held]["if"]
    assert "!inputs.require_same_tables" in cond
    assert "steps.published.outputs.before != 'true'" in cond
    assert "git " not in steps[held]["run"]


def test_dry_run_zips_are_kept_only_while_publishing_is_off(wf):
    """D-79: dry-run zips are a 7-day artifact before launch, and none once publishing is on."""
    steps = _steps(wf)
    package = _index(steps, "Package release assets (dry run)")
    keep = _index(steps, "Keep the dry-run zips")
    publish = _index(steps, "Publish releases")
    assert package < keep < publish
    step = steps[keep]
    assert step["if"] == "steps.validate.outcome == 'success' && vars.BC_DATASET_PUBLISH != 'true'"
    assert step["continue-on-error"] is True
    assert step["uses"].startswith("actions/upload-artifact@")
    assert step["with"]["path"] == "dist/"
    assert step["with"]["retention-days"] == 7
