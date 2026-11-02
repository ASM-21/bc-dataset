import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tools import ship_check

REPO = Path(__file__).resolve().parents[2]
ANDREW = "77601626+ASM-21@users.noreply.github.com"
IGNORE = shutil.ignore_patterns(".git", ".venv", "__pycache__", ".ruff_cache", ".pytest_cache",
                                ".cache", "node_modules")


def git(repo, *args, email=ANDREW):
    subprocess.run(["git", "-c", "user.name=Andrew Morrissey", "-c", f"user.email={email}",
                    "-c", "commit.gpgsign=false", *args], cwd=repo, check=True,
                   capture_output=True)


def commit_all(repo, email=ANDREW, message="commit"):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", message, email=email)


def run(repo):
    return ship_check.main(["--root", str(repo)])


def write_identity(repo, name="SYNTHETIC-shipped"):
    url = f"https://github.com/ASM-21/{name}"
    (repo / "project.json").write_text(json.dumps(
        {"repo_name": name, "repo_url": url, "year": 2026, "description": "x"}), "utf-8")
    (repo / "CITATION.cff").write_text(
        f'cff-version: 1.2.0\ntitle: "{name}"\nrepository-code: "{url}"\n', "utf-8")


@pytest.fixture
def clean(tmp_path):
    """A minimal repo that passes ship-check."""
    repo = tmp_path / "repo"
    (repo / "tools").mkdir(parents=True)
    shutil.copy(REPO / "tools" / "ship_check.toml", repo / "tools" / "ship_check.toml")
    shutil.copy(REPO / "tools" / "site_offline_allow.txt", repo / "tools")
    write_identity(repo)
    (repo / "README.md").write_text("# SYNTHETIC-shipped\n\nA clean readme.\n", "utf-8")
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / ".github" / "workflows" / "ci.yml").write_text(
        "steps:\n  - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1\n",
        "utf-8")
    git(repo, "init", "-q")
    commit_all(repo)
    return repo


def failures_for(repo, capsys, check):
    assert run(repo) == 1
    err = capsys.readouterr().err
    return [line for line in err.splitlines() if line.startswith(f"FAIL [{check}]")]


def test_clean_repo_passes(clean, capsys):
    assert run(clean) == 0
    assert "ready to ship" in capsys.readouterr().out


def test_planted_placeholder(clean, capsys):
    (clean / "docs").mkdir()
    (clean / "docs" / "ACCURACY.md").write_text("Status table: TBD\n", "utf-8")
    lines = failures_for(clean, capsys, "placeholder")
    assert lines == ["FAIL [placeholder] docs/ACCURACY.md:1: placeholder word 'TBD'"]


@pytest.mark.parametrize("word", ["TODO", "FIXME", "YOUR_NAME", "lorem", "Lorem"])
def test_each_placeholder_word(clean, capsys, word):
    (clean / "notes.txt").write_text(f"x {word} y\n", "utf-8")
    assert failures_for(clean, capsys, "placeholder")


def test_placeholder_scan_skips_listed_files(clean):
    (clean / "CLAUDE.md").write_text("never ship TODO\n", "utf-8")
    (clean / "docs").mkdir()
    (clean / "docs" / "SPEC.md").write_text("YOUR_NAME\n", "utf-8")
    (clean / "tests" / "tools").mkdir(parents=True)
    (clean / "tests" / "tools" / "test_x.py").write_text("# FIXME planted\n", "utf-8")
    assert run(clean) == 0


def test_planted_skeleton_marker(clean, capsys):
    (clean / "docs").mkdir()
    (clean / "docs" / "RECON.md").write_text("<!-- " + "skeleton -->\n# Recon\n", "utf-8")
    assert failures_for(clean, capsys, "skeleton")


def test_planted_em_dash_and_en_dash(clean, capsys):
    (clean / "README.md").write_text("A tool — for players.\nPages 1–2.\n", "utf-8")
    lines = failures_for(clean, capsys, "dashes")
    assert lines == ["FAIL [dashes] README.md:1: em dash; use a comma, colon, period or hyphen",
                     "FAIL [dashes] README.md:2: en dash; use a comma, colon, period or hyphen"]


def test_planted_external_url_in_site(clean, capsys):
    (clean / "site").mkdir()
    (clean / "site" / "index.html").write_text(
        '<html lang="en"><script src="https://cdn.example.com/x.js"></script></html>', "utf-8")
    lines = failures_for(clean, capsys, "site")
    assert lines == ["FAIL [site] site/index.html:1: <script src>: https://cdn.example.com/x.js"]


def test_wrong_commit_author(clean, capsys):
    (clean / "extra.md").write_text("more\n", "utf-8")
    commit_all(clean, email="someone@example.com", message="wrong author")
    lines = failures_for(clean, capsys, "authors")
    assert len(lines) == 1 and "'someone@example.com' is not allowed" in lines[0]


def test_bot_author_is_allowed(clean):
    commit_all(clean, email="41898282+github-actions[bot]@users.noreply.github.com")
    assert run(clean) == 0


def test_not_a_git_repo_fails(clean, capsys):
    shutil.rmtree(clean / ".git")
    assert failures_for(clean, capsys, "authors")


def test_planted_secret(clean, capsys):
    token = "ghp_" + "A1b2C3d4" * 5  # built at run time so this file holds no token
    (clean / "config.py").write_text(f'TOKEN = "{token}"\n', "utf-8")
    assert failures_for(clean, capsys, "secrets")


def test_private_key_block(clean, capsys):
    (clean / "key.txt").write_text("-----BEGIN " + "RSA PRIVATE KEY-----\nabc\n", "utf-8")
    assert failures_for(clean, capsys, "secrets")


def test_unverified_action_sha(clean, capsys):
    (clean / ".github" / "workflows" / "x.yml").write_text(
        "steps:\n  - uses: some/action@abc # v1 # SHA UNVERIFIED\n", "utf-8")
    lines = failures_for(clean, capsys, "actions")
    assert lines and lines[0].startswith("FAIL [actions] .github/workflows/x.yml:2")


def test_forbidden_media_and_allowed_preview(clean, capsys):
    (clean / ".github" / "social-preview.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    assert run(clean) == 0
    (clean / "docs").mkdir()
    (clean / "docs" / "SYNTHETIC_sprite.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (clean / "dump.zip").write_bytes(b"PK\x03\x04")
    capsys.readouterr()
    lines = failures_for(clean, capsys, "media")
    assert {line.split()[2].rstrip(":") for line in lines} == {"docs/SYNTHETIC_sprite.png",
                                                               "dump.zip"}


def test_large_data_file_outside_allowed_folders(clean, capsys):
    big = json.dumps({"SYNTHETIC_rows": ["x" * 100] * 3000})
    (clean / "out").mkdir()
    (clean / "out" / "SYNTHETIC_big.json").write_text(big, "utf-8")
    (clean / "tests" / "fixtures").mkdir(parents=True)
    (clean / "tests" / "fixtures" / "SYNTHETIC_big.json").write_text(big, "utf-8")
    lines = failures_for(clean, capsys, "data-size")
    assert len(lines) == 1 and "out/SYNTHETIC_big.json" in lines[0]


def test_listed_large_file_is_allowed(clean, capsys):
    big = json.dumps({"SYNTHETIC_rows": ["x" * 100] * 3000})
    (clean / "registry").mkdir()
    (clean / "registry" / "columns.yml").write_text(big, "utf-8")
    (clean / "registry" / "SYNTHETIC_other.yml").write_text(big, "utf-8")
    lines = failures_for(clean, capsys, "data-size")
    assert len(lines) == 1 and "registry/SYNTHETIC_other.yml" in lines[0]


def test_template_identity_and_citation_mismatch(clean, capsys):
    write_identity(clean, name="bc-template")
    assert failures_for(clean, capsys, "template")
    write_identity(clean)
    (clean / "CITATION.cff").write_text('title: "bc-template"\n', "utf-8")
    lines = failures_for(clean, capsys, "template")
    assert any("CITATION.cff" in line for line in lines)


def test_template_leftovers(clean, capsys):
    (clean / "template_demo").mkdir()
    (clean / "template_demo" / "README.md").write_text("demo\n", "utf-8")
    (clean / "TEMPLATE_README.md").write_text("start here\n", "utf-8")
    (clean / "claims").mkdir()
    (clean / "claims" / "template_demo.py").write_text("CLAIMS = {}\n", "utf-8")
    lines = failures_for(clean, capsys, "template")
    joined = "\n".join(lines)
    assert "template_demo/" in joined and "TEMPLATE_README.md" in joined
    assert "claims/template_demo.py" in joined


def test_bad_config_is_exit_2(clean, capsys):
    (clean / "tools" / "ship_check.toml").write_text("max_data_file_kb = 1\n", "utf-8")
    assert run(clean) == 2


# ---- the real template -------------------------------------------------------
# These two tests describe bc-template itself. A repo started from the template
# deletes TEMPLATE_README.md in its first commit, and from then on they skip:
# that repo meets ship-check for real at the end of Stage 2.

only_in_template = pytest.mark.skipif(
    not (REPO / "TEMPLATE_README.md").is_file(),
    reason="runs only in bc-template itself (TEMPLATE_README.md is gone)",
)


def copy_template(tmp_path):
    dst = tmp_path / "copy"
    shutil.copytree(REPO, dst, ignore=IGNORE)
    git(dst, "init", "-q")
    commit_all(dst)
    return dst


@only_in_template
def test_untouched_template_fails(tmp_path, capsys):
    repo = copy_template(tmp_path)
    assert run(repo) == 1
    err = capsys.readouterr().err
    assert "FAIL [template] template_demo/" in err
    assert "FAIL [template] TEMPLATE_README.md" in err
    assert "FAIL [template] project.json: still names the template" in err
    assert "FAIL [skeleton] README.md:1" in err
    for check in ("placeholder", "dashes", "media", "data-size", "secrets", "authors",
                  "actions", "site"):
        assert f"[{check}]" not in err, f"unexpected {check} failure on the template"


@only_in_template
def test_finished_copy_of_template_passes(tmp_path, capsys):
    repo = copy_template(tmp_path)
    # What M1 to M4 do to the template's own files: remove the demo and this
    # file, replace every skeleton (here: just drop the marker line), and give
    # the repo its own identity.
    shutil.rmtree(repo / "template_demo")
    for path in list(repo.rglob("*")):
        if path.is_file() and "template_demo" in path.name.lower():
            path.unlink()
    (repo / "TEMPLATE_README.md").unlink()
    marker = re.compile(r"^<!-- skeleton -->\n", re.M)
    for path in repo.rglob("*.md"):
        if ".git" in path.parts:
            continue
        text = path.read_text("utf-8")
        if marker.search(text):
            path.write_text(marker.sub("", text), "utf-8")
    for name in ("project.json", "CITATION.cff"):
        path = repo / name
        path.write_text(path.read_text("utf-8").replace("bc-template", "SYNTHETIC-shipped"),
                        "utf-8")
    commit_all(repo, message="finish")
    assert run(repo) == 0, capsys.readouterr().err
