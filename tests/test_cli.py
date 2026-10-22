"""CLI behaviour: help text, plain errors and exit codes."""

from __future__ import annotations

from pathlib import Path

import pytest

from bc_dataset import cli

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
    assert "disabled" in capsys.readouterr().err


def test_run_on_fixtures(tmp_path, capsys):
    code = cli.main(["run", "--input", str(ROOT / "fixtures" / "SYNTHETIC_bcdata"),
                     "--work", str(tmp_path)])
    assert code == 0
    assert (tmp_path / "dist" / "en-0.1.0" / "bc-dataset-en-0.1.0.zip").is_file()
