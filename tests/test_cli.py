"""CLI behaviour: help text, plain errors and exit codes."""

from __future__ import annotations

from pathlib import Path

import pytest

from bc_dataset import cli, registry

ROOT = Path(__file__).resolve().parent.parent


def test_help_has_examples(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--help"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert out.count("bc-dataset ") >= 3
    assert "exit codes" in out


def test_missing_input_is_a_plain_error(tmp_path, capsys):
    code = cli.main(["build", "--input", str(tmp_path / "nothing"), "--out", str(tmp_path / "o")])
    err = capsys.readouterr().err
    assert code == 2
    assert "error:" in err and "what to do:" in err and "Traceback" not in err


def test_forgejo_is_disabled(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("BC_DATASET_FORGEJO_ENABLED", raising=False)
    code = cli.main(["fetch", "--source", "forgejo", "--dest", str(tmp_path)])
    assert code == 3
    err = capsys.readouterr().err
    assert "disabled" in err
    # Audit 2 (A2-m2): robots.txt was read exactly (D-38); it does not bar git fetches.
    assert "appears to refuse" not in err and "D-38" in err


def test_find_root_after_pip_install(tmp_path):
    # Stage 3 audit: after `pip install`, the package has no registry/ next to it,
    # so every command failed with a misleading "missing file" error.
    site = tmp_path / "site-packages-parent"
    site.mkdir()
    assert registry.find_root(package_root=site, cwd=ROOT) == ROOT
    assert registry.find_root(package_root=ROOT, cwd=site) == ROOT
    assert registry.find_root(package_root=site, cwd=tmp_path) == site


def test_missing_registry_says_run_from_a_clone(tmp_path, capsys):
    code = cli.main(["--registry", str(tmp_path / "registry" / "columns.yml"), "schemas",
                     "--check"])
    err = capsys.readouterr().err
    assert code == 2
    assert "clone" in err and "Traceback" not in err


def test_run_on_fixtures(tmp_path, capsys):
    code = cli.main(["run", "--input", str(ROOT / "fixtures" / "SYNTHETIC_bcdata"),
                     "--work", str(tmp_path)])
    assert code == 0
    assert (tmp_path / "dist" / "en-0.1.0" / "bc-dataset-en-0.1.0.zip").is_file()


def test_build_workflow_has_a_fixtures_dry_run():
    """Audit m10 / spec criterion 5: build.yml can run the release path on the fixtures alone."""
    import yaml
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8"))
    on = wf.get("on", wf.get(True))
    assert on["workflow_dispatch"]["inputs"]["fixtures"]["default"] is False
    job = wf["jobs"]["fixtures-dry-run"]
    assert job["if"] == "${{ inputs.fixtures }}"
    assert job["permissions"] == {"contents": "read"}
    assert any(step.get("run") == "make fixtures-run" for step in job["steps"])
    assert wf["jobs"]["build"]["if"] == "${{ !inputs.fixtures }}"
