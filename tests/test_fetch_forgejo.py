"""The forgejo fetch backend, against a local git repository in the Forgejo layout.

No network: the "server" is a repository in a temporary folder, reached through
file://, with partial clone allowed. Its files are copies of the SYNTHETIC
fixtures (not game data), laid out as game_data/<region>/<version>/.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from bc_dataset import cli, fetch, pipeline, rawio, validate
from tests.conftest import FIXTURE_INPUT


def _git(cwd: Path, *args: str) -> str:
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
    return subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True,
                          text=True).stdout


@pytest.fixture(scope="module")
def forgejo_repo(tmp_path_factory) -> dict[str, str]:
    """A repository shaped like BCData on Forgejo, with two commits."""
    repo = tmp_path_factory.mktemp("forgejo") / "BCData"
    repo.mkdir()
    _git(repo, "init", "--quiet", "--initial-branch", "main")
    data = repo / "game_data"
    # An older en version whose unit file differs, so a wrong selection shows up.
    shutil.copytree(FIXTURE_INPUT / "0.1.0en", data / "en" / "0.0.9")
    (data / "en" / "0.0.9" / "DataLocal" / "unit001.csv").write_text("1,2,3\n", encoding="utf-8")
    shutil.copytree(FIXTURE_INPUT / "0.1.1jp", data / "jp" / "0.1.1")
    (data / "en" / "README.md").write_text("not a version folder\n", encoding="utf-8")
    (repo / "metadata.json").write_text("{}\n", encoding="utf-8")
    # The GitHub copy's version list; the forgejo backend must never read it.
    (repo / "latest.txt").write_text("0.0.9en\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "--quiet", "-m", "first")
    first = _git(repo, "rev-parse", "HEAD").strip()
    shutil.copytree(FIXTURE_INPUT / "0.1.0en", data / "en" / "0.1.0")
    # Files the parser does not read, which a sparse checkout must leave out.
    (data / "en" / "0.1.0" / "DataLocal" / "SYNTHETIC_unread.csv").write_text("1\n",
                                                                             encoding="utf-8")
    (data / "en" / "0.1.0" / "resLocal" / "Unit_Explanation1_fr.csv").write_text(
        "SYNTHETIC|x\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "--quiet", "-m", "second")
    _git(repo, "config", "uploadpack.allowFilter", "true")
    return {"url": repo.as_uri(), "first": first,
            "head": _git(repo, "rev-parse", "HEAD").strip()}


def test_newest_per_region(forgejo_repo, tmp_path):
    dest = tmp_path / "in"
    manifest = fetch.fetch_forgejo(dest, regions=["en", "jp"], repo=forgejo_repo["url"])
    assert manifest["source_commit"] == forgejo_repo["head"]
    assert manifest["folders"] == ["0.1.0en", "0.1.1jp"]
    assert manifest["folder_paths"] == {"0.1.0en": "game_data/en/0.1.0",
                                        "0.1.1jp": "game_data/jp/0.1.1"}
    assert manifest["versions_available"] == {"en": ["0.0.9", "0.1.0"], "jp": ["0.1.1"]}
    on_disk = json.loads((dest / "fetch_manifest.json").read_text(encoding="utf-8"))
    assert on_disk == manifest
    checkout = dest / "checkout"
    en = checkout / "game_data" / "en" / "0.1.0"
    assert (en / "DataLocal" / "unit001.csv").is_file()
    assert (en / "resLocal" / "Unit_Explanation1_en.csv").is_file()
    # Only the parser's files: not the unread DataLocal file, not another language,
    # not the old version, not the repo's top-level files.
    assert not (en / "DataLocal" / "SYNTHETIC_unread.csv").exists()
    assert not (en / "resLocal" / "Unit_Explanation1_fr.csv").exists()
    assert not (checkout / "game_data" / "en" / "0.0.9").exists()
    assert not (checkout / "latest.txt").exists()
    assert not (checkout / "metadata.json").exists()


def test_regions_without_versions_fail_closed(forgejo_repo, tmp_path):
    with pytest.raises(fetch.FetchError, match="kr"):
        fetch.fetch_forgejo(tmp_path / "in", regions=["en", "kr"], repo=forgejo_repo["url"])


def test_all_versions_from_a_minimum(forgejo_repo, tmp_path):
    manifest = fetch.fetch_forgejo(tmp_path / "a", regions=["en"], selection="all",
                                   repo=forgejo_repo["url"])
    assert manifest["folders"] == ["0.0.9en", "0.1.0en"]
    manifest = fetch.fetch_forgejo(tmp_path / "b", regions=["en"], selection="all",
                                   min_version="0.1.0", repo=forgejo_repo["url"])
    assert manifest["folders"] == ["0.1.0en"]


def test_pinned_commit(forgejo_repo, tmp_path):
    manifest = fetch.fetch_forgejo(tmp_path / "in", commit=forgejo_repo["first"],
                                   regions=["en"], repo=forgejo_repo["url"])
    assert manifest["source_commit"] == forgejo_repo["first"]
    # At the first commit only 0.0.9 exists, so it is the newest.
    assert manifest["folders"] == ["0.0.9en"]
    assert manifest["versions_available"] == {"en": ["0.0.9"]}


def test_versions_come_from_the_tree_not_latest_txt(forgejo_repo, tmp_path):
    manifest = fetch.fetch_forgejo(tmp_path / "in", regions=["en"], repo=forgejo_repo["url"])
    # latest.txt names 0.0.9en; the tree's newest is 0.1.0.
    assert manifest["folders"] == ["0.1.0en"]
    assert manifest["versions_available"]["en"] == ["0.0.9", "0.1.0"]


def test_build_from_a_forgejo_fetch_equals_the_fixture_build(forgejo_repo, tmp_path, reg):
    dest = tmp_path / "in"
    fetch.fetch_forgejo(dest, regions=["en", "jp"], repo=forgejo_repo["url"])
    out = tmp_path / "out"
    pipeline.build_all(dest, out, reg, None)
    direct = tmp_path / "direct"
    pipeline.build_all(FIXTURE_INPUT, direct, reg, None)
    for region_dir in sorted(direct.iterdir()):
        mine = validate.load_build(out / region_dir.name, reg)
        theirs = validate.load_build(region_dir, reg)
        for table, rows in theirs.items():
            if table == "_versions":
                continue
            assert mine[table] == rows, table


def test_build_refuses_several_versions_of_one_region(forgejo_repo, tmp_path, reg):
    dest = tmp_path / "in"
    fetch.fetch_forgejo(dest, regions=["en"], selection="all", repo=forgejo_repo["url"])
    code = cli.main(["build", "--input", str(dest), "--out", str(tmp_path / "out")])
    assert code == 2


def test_sparse_patterns_cover_every_parser_file():
    patterns = fetch.sparse_patterns("game_data/jp/15.7.2", "jp")
    assert len(patterns) == len(rawio.PARSER_FILES)
    assert "/game_data/jp/15.7.2/resLocal/Unit_Explanation*_ja.csv" in patterns
    assert all(p.startswith("/game_data/jp/15.7.2/") for p in patterns)


def test_bad_arguments(tmp_path):
    with pytest.raises(fetch.FetchError, match="commit"):
        fetch.fetch_forgejo(tmp_path / "a", commit="main")
    with pytest.raises(fetch.FetchError, match="version"):
        fetch.fetch_forgejo(tmp_path / "b", min_version="latest")
    with pytest.raises(fetch.FetchError, match="selection"):
        fetch.select_versions(["1.0.0"], "oldest", None)


def test_destination_must_be_empty(forgejo_repo, tmp_path):
    (tmp_path / "in" / "checkout").mkdir(parents=True)
    with pytest.raises(fetch.FetchError, match="already exists"):
        fetch.fetch_forgejo(tmp_path / "in", regions=["en"], repo=forgejo_repo["url"])


@pytest.mark.parametrize("status", ["403", "429"])
def test_403_and_429_stop_without_retry(monkeypatch, tmp_path, capsys, status):
    calls = []

    def fake_run(args, **kwargs):
        calls.append(args)
        stderr = (f"fatal: unable to access '{fetch.FORGEJO_REPO}/': The requested URL "
                  f"returned error: {status}\n") if args[1] == "fetch" else ""
        return subprocess.CompletedProcess(args, 128 if stderr else 0, "", stderr)

    monkeypatch.setattr(fetch.subprocess, "run", fake_run)
    code = cli.main(["fetch", "--source", "forgejo", "--dest", str(tmp_path / "in")])
    assert code == 4
    err = capsys.readouterr().err
    assert f"HTTP {status}" in err and "Traceback" not in err
    assert sum(1 for c in calls if c[1] == "fetch") == 1


def test_git_runs_with_the_user_agent_and_no_lazy_fetch(monkeypatch, tmp_path):
    seen = []

    def fake_run(args, **kwargs):
        seen.append((args, kwargs["env"]))
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(fetch.subprocess, "run", fake_run)
    fetch._git(["ls-tree", "HEAD"])
    fetch._git(["checkout", "HEAD"], lazy_fetch=True)
    assert all("github.com/ASM-21/bc-dataset" in env["GIT_HTTP_USER_AGENT"] for _, env in seen)
    assert seen[0][1].get("GIT_NO_LAZY_FETCH") == "1"
    assert "GIT_NO_LAZY_FETCH" not in seen[1][1] or os.environ.get("GIT_NO_LAZY_FETCH")


def test_no_web_paths_in_the_fetch_code():
    # robots.txt on the Forgejo host disallows raw, archive, API and release paths; git's own
    # fetch paths are what the maintainer was told about (docs/LIVE_DATA.md).
    source = Path(fetch.__file__).read_text(encoding="utf-8")
    for path in ("/raw/", "/archive/", "/api/", "/releases/download", "/src/", "/media/"):
        assert path not in source, path
    assert "urllib" not in source and "polite_http" not in source


def test_select_requires_forgejo(tmp_path, capsys):
    code = cli.main(["fetch", "--source", "github-mirror", "--dest", str(tmp_path),
                     "--select", "all"])
    assert code == 2


def _latest(path: Path, repo: str, commit: str) -> Path:
    regions = {r: {"source_commit": commit, "source_repo": repo, "game_version": "0.1.0"}
               for r in ("en", "jp")}
    path.write_text(json.dumps({"regions": regions}), encoding="utf-8")
    return path


def _upstream(tmp_path: Path, latest: Path, source: str = "forgejo") -> dict[str, str]:
    out = tmp_path / "github_output"
    out.unlink(missing_ok=True)
    code = cli.main(["upstream", "--source", source, "--latest", str(latest),
                     "--github-output", str(out)])
    assert code == 0
    return dict(line.split("=", 1) for line in out.read_text(encoding="utf-8").splitlines())


def test_upstream_forgejo_unchanged_and_moved(forgejo_repo, tmp_path, monkeypatch, capsys):
    # The scheduled build asks Forgejo, not the GitHub copy (D-68).
    monkeypatch.setattr(fetch, "FORGEJO_REPO", forgejo_repo["url"])
    same = _upstream(tmp_path, _latest(tmp_path / "a.json", forgejo_repo["url"],
                                       forgejo_repo["head"]))
    assert same == {"changed": "false", "head": forgejo_repo["head"]}
    assert "forgejo HEAD" in capsys.readouterr().out
    moved = _upstream(tmp_path, _latest(tmp_path / "b.json", forgejo_repo["url"],
                                        forgejo_repo["first"]))
    assert moved == {"changed": "true", "head": forgejo_repo["head"]}
    assert _upstream(tmp_path, tmp_path / "missing.json")["changed"] == "true"


def test_upstream_counts_a_latest_json_from_the_other_source_as_a_change(
        forgejo_repo, tmp_path, monkeypatch):
    # A LATEST.json built from Forgejo, checked against the GitHub copy, is a change (and the
    # reverse), which is why the workflow must ask the source it fetches from.
    monkeypatch.setattr(fetch, "FORGEJO_REPO", forgejo_repo["url"])
    monkeypatch.setattr(fetch, "MIRROR_REPO", forgejo_repo["url"] + "-mirror")
    shutil.copytree(Path(forgejo_repo["url"].removeprefix("file://")),
                    Path(forgejo_repo["url"].removeprefix("file://") + "-mirror"),
                    dirs_exist_ok=True)
    latest = _latest(tmp_path / "a.json", forgejo_repo["url"], forgejo_repo["head"])
    assert _upstream(tmp_path, latest, "forgejo")["changed"] == "false"
    assert _upstream(tmp_path, latest, "github-mirror")["changed"] == "true"


def test_upstream_forgejo_is_one_ls_remote_with_the_user_agent(monkeypatch, tmp_path):
    calls = []

    def fake_run(args, **kwargs):
        calls.append((args, kwargs["env"]))
        return subprocess.CompletedProcess(args, 0, f"{'a' * 40}\tHEAD\n", "")

    monkeypatch.setattr(fetch.subprocess, "run", fake_run)
    out = _upstream(tmp_path, tmp_path / "missing.json")
    assert out["head"] == "a" * 40
    assert len(calls) == 1
    args, env = calls[0]
    assert args == ["git", "ls-remote", fetch.FORGEJO_REPO, "HEAD"]
    assert env["GIT_HTTP_USER_AGENT"] == fetch.USER_AGENT
    assert env["GIT_NO_LAZY_FETCH"] == "1"


@pytest.mark.parametrize("status", ["403", "429"])
def test_upstream_forgejo_403_and_429_stop_with_exit_4(monkeypatch, tmp_path, capsys, status):
    calls = []

    def fake_run(args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(
            args, 128, "", f"fatal: unable to access '{fetch.FORGEJO_REPO}/': The requested URL "
                           f"returned error: {status}\n")

    monkeypatch.setattr(fetch.subprocess, "run", fake_run)
    out = tmp_path / "github_output"
    code = cli.main(["upstream", "--source", "forgejo", "--latest", str(tmp_path / "x.json"),
                     "--github-output", str(out)])
    assert code == 4
    err = capsys.readouterr().err
    assert f"HTTP {status}" in err and "Traceback" not in err
    assert len(calls) == 1
    assert not out.exists()


def test_build_one_folder_of_a_many_version_input(forgejo_repo, tmp_path):
    dest = tmp_path / "in"
    fetch.fetch_forgejo(dest, regions=["en"], selection="all", repo=forgejo_repo["url"])
    out = tmp_path / "out"
    assert cli.main(["build", "--input", str(dest), "--out", str(out), "--folder", "0.1.0en"]) == 0
    assert [p.name for p in out.iterdir() if p.is_dir()] == ["en-0.1.0"]
    assert cli.main(["build", "--input", str(dest), "--out", str(out), "--folder", "9.9.9en"]) == 2
