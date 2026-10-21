import os
import subprocess
from datetime import UTC, datetime, timedelta

import pytest

from tools import keepalive

T0 = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.mark.parametrize(
    ("age", "expected"),
    [
        (timedelta(days=0), False),
        (timedelta(days=10), False),
        (timedelta(days=45), False),  # exactly 45 days is not "older than 45 days"
        (timedelta(days=45, seconds=1), True),
        (timedelta(days=52), True),
        (timedelta(days=400), True),
        (timedelta(days=-3), False),  # clock skew: commit in the future
    ],
)
def test_decision(age, expected):
    assert keepalive.needs_keepalive(T0, T0 + age) is expected


def test_custom_threshold():
    assert keepalive.needs_keepalive(T0, T0 + timedelta(days=8), threshold_days=7)


def test_parse_time_requires_timezone():
    assert keepalive.parse_time("2026-01-01T00:00:00Z") == T0
    with pytest.raises(ValueError):
        keepalive.parse_time("2026-01-01T00:00:00")


def _repo(tmp_path, commit_date: str):
    env = dict(os.environ, GIT_COMMITTER_DATE=commit_date, GIT_AUTHOR_DATE=commit_date)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    for key, value in (("user.name", "SYNTHETIC tester"), ("user.email", "t@example.invalid"),
                       ("commit.gpgsign", "false")):
        subprocess.run(["git", "config", key, value], cwd=tmp_path, check=True)
    (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=tmp_path, check=True, env=env)
    return tmp_path


def _count(repo):
    out = subprocess.run(["git", "rev-list", "--count", "HEAD"], cwd=repo, check=True,
                         capture_output=True, text=True)
    return int(out.stdout)


def test_quiet_repo_gets_one_commit(tmp_path, monkeypatch):
    repo = _repo(tmp_path, "2026-01-01T00:00:00Z")
    out_file = tmp_path / "gh_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out_file))
    assert keepalive.main(["--root", str(repo), "--now", "2026-03-01T00:00:00Z"]) == 0
    assert _count(repo) == 2
    text = (repo / ".github" / "keepalive.txt").read_text("utf-8")
    assert text.startswith("Last keepalive commit: 2026-03-01\n")
    assert "committed=true" in out_file.read_text("utf-8")
    # The new commit is recent, so the next weekly run does nothing.
    assert keepalive.main(["--root", str(repo)]) == 0
    assert _count(repo) == 2


def test_active_repo_is_left_alone(tmp_path):
    repo = _repo(tmp_path, "2026-01-01T00:00:00Z")
    assert keepalive.main(["--root", str(repo), "--now", "2026-02-10T00:00:00Z"]) == 0
    assert _count(repo) == 1
    assert not (repo / ".github" / "keepalive.txt").exists()


def test_dry_run_changes_nothing(tmp_path, capsys):
    repo = _repo(tmp_path, "2026-01-01T00:00:00Z")
    assert keepalive.main(["--root", str(repo), "--now", "2026-06-01T00:00:00Z",
                           "--dry-run"]) == 0
    assert _count(repo) == 1
    assert "would commit" in capsys.readouterr().out


def test_not_a_repo_is_reported(tmp_path, capsys):
    assert keepalive.main(["--root", str(tmp_path)]) == 2
    assert "what to do" in capsys.readouterr().err
