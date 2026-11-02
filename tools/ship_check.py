"""Final gate before a repo ships: run by `make ship-check`.

It fails on any of these (settings in tools/ship_check.toml):
  placeholder   placeholder words (TODO, FIXME, YOUR_NAME, lorem, TBD) in text
                files, except CLAUDE.md, docs/SPEC.md, this file and tests/tools/
  skeleton      leftover skeleton markers (same exceptions)
  template      the template_demo/ folder or any path named template_demo,
                TEMPLATE_README.md, project.json still naming the template,
                CITATION.cff not matching project.json
  dashes        em dashes or en dashes in docs (.md, .txt, .cff, .html, NOTICE,
                issue forms)
  media         image, audio, video or archive files other than allowed_media
  data-size     data files over max_data_file_kb outside allowed_data_dirs, except the
                exact paths in the optional allowed_large_files
  site          resource loads from other origins in site/
  secrets       token, key and password patterns
  authors       commit author addresses outside allowed_author_emails
  actions       workflow lines marked "# SHA UNVERIFIED"

Examples:
  python tools/ship_check.py
  python tools/ship_check.py --config tools/ship_check.toml

Exit codes: 0 ready to ship, 1 at least one check failed, 2 bad config.
It is expected to fail on the untouched template.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.site_offline_check import load_allowlist, scan_site  # noqa: E402

TEMPLATE_NAME = "bc-template"
PLACEHOLDER_SKIP_FILES = {"CLAUDE.md", "docs/SPEC.md", "tools/ship_check.py"}
PLACEHOLDER_SKIP_DIRS = ("tests/tools/",)
PLACEHOLDER_RE = re.compile(r"\b(TODO|FIXME|TBD|YOUR_NAME)\b|\b([Ll]orem|LOREM)\b")
SKELETON_MARK = "<!-- " + "skeleton -->"
DASH_RE = re.compile("[–—]")
DOC_SUFFIXES = {".md", ".txt", ".cff", ".html", ".htm"}
MEDIA_SUFFIXES = {
    # images
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".svg", ".tif", ".tiff",
    ".avif", ".heic", ".psd",
    # audio
    ".mp3", ".wav", ".ogg", ".oga", ".m4a", ".flac", ".aac", ".opus",
    # video
    ".mp4", ".m4v", ".webm", ".mov", ".avi", ".mkv",
    # archives and packages
    ".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".zst", ".apk", ".ipa",
    ".obb", ".xapk", ".jar",
}
DATA_SUFFIXES = {
    ".json", ".jsonl", ".ndjson", ".csv", ".tsv", ".yml", ".yaml", ".xml", ".parquet",
    ".sqlite", ".sqlite3", ".db", ".feather", ".arrow", ".pkl", ".npy", ".npz", ".bin", ".dat",
}
SECRET_PATTERNS = [
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("private key", re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----")),
    ("Slack token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("assigned secret", re.compile(
        r"(?i)\b(?:api[_-]?key|secret|passw(?:or)?d|access[_-]?token|auth[_-]?token)"
        r"\s*[:=]\s*[\"'][^\"'\s${}<>]{20,}[\"']")),
]
UNVERIFIED_SHA = "# SHA UNVERIFIED"
IGNORED_DIRS = {".git", ".venv", "node_modules", "__pycache__", ".ruff_cache",
                ".pytest_cache", ".cache"}


@dataclass
class Failure:
    check: str
    where: str
    detail: str

    def __str__(self) -> str:
        return f"FAIL [{self.check}] {self.where}: {self.detail}"


def load_config(path: Path) -> dict:
    with path.open("rb") as handle:
        config = tomllib.load(handle)
    for key in ("max_data_file_kb", "allowed_data_dirs", "allowed_media",
                "allowed_author_emails"):
        if key not in config:
            raise ValueError(f"{path}: missing setting {key!r}")
    return config


def is_git_repo(root: Path) -> bool:
    result = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=root,
                            capture_output=True, text=True, check=False)
    return result.returncode == 0 and Path(result.stdout.strip()).resolve() == root.resolve()


def list_files(root: Path) -> list[str]:
    """Tracked plus untracked-but-not-ignored files, as POSIX paths."""
    if is_git_repo(root):
        result = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=root, capture_output=True, check=True,
        )
        names = sorted({n for n in result.stdout.decode("utf-8").split("\0") if n})
        return [n for n in names if (root / n).is_file()]
    files = []
    for path in root.rglob("*"):
        rel_parts = path.relative_to(root).parts
        if path.is_file() and not IGNORED_DIRS.intersection(rel_parts):
            files.append(path.relative_to(root).as_posix())
    return sorted(files)


def read_text(path: Path) -> str | None:
    data = path.read_bytes()
    if b"\0" in data[:8192]:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _line(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def placeholder_skipped(rel: str) -> bool:
    return rel in PLACEHOLDER_SKIP_FILES or rel.startswith(PLACEHOLDER_SKIP_DIRS)


def is_doc(rel: str) -> bool:
    return (Path(rel).suffix.lower() in DOC_SUFFIXES or rel == "NOTICE"
            or rel.startswith(".github/ISSUE_TEMPLATE/"))


def check_files(root: Path, files: list[str], config: dict) -> list[Failure]:
    failures: list[Failure] = []
    allowed_media = set(config["allowed_media"])
    data_dirs = set(config["allowed_data_dirs"])
    large_files = set(config.get("allowed_large_files", []))
    max_bytes = int(config["max_data_file_kb"]) * 1024
    for rel in files:
        path = root / rel
        suffix = path.suffix.lower()
        parts = Path(rel).parts
        if not rel.startswith("template_demo/") and any(
                "template_demo" in part.lower() for part in parts):
            failures.append(Failure("template", rel, "template demo file still present; "
                                    "delete it (M1)"))
        if rel == "TEMPLATE_README.md":
            failures.append(Failure("template", rel, "delete TEMPLATE_README.md"))
        if suffix in MEDIA_SUFFIXES and rel not in allowed_media:
            failures.append(Failure("media", rel, "image, audio, video or archive files are "
                                    "not allowed (no game assets, no dumps)"))
        if (suffix in DATA_SUFFIXES and not data_dirs.intersection(parts[:-1])
                and rel not in large_files):
            size = path.stat().st_size
            if size > max_bytes:
                failures.append(Failure(
                    "data-size", rel,
                    f"{size // 1024} KB is over {config['max_data_file_kb']} KB outside "
                    f"{', '.join(sorted(data_dirs))}/ (raw dumps are not allowed)"))
        text = read_text(path)
        if text is None:
            continue
        if not placeholder_skipped(rel):
            for m in PLACEHOLDER_RE.finditer(text):
                failures.append(Failure("placeholder", f"{rel}:{_line(text, m.start())}",
                                        f"placeholder word {m.group(0)!r}"))
            idx = text.find(SKELETON_MARK)
            if idx != -1:
                failures.append(Failure("skeleton", f"{rel}:{_line(text, idx)}",
                                        "skeleton marker left; replace the skeleton with real "
                                        "content and remove the marker"))
        if is_doc(rel):
            for m in DASH_RE.finditer(text):
                name = "em dash" if m.group(0) == "—" else "en dash"
                failures.append(Failure("dashes", f"{rel}:{_line(text, m.start())}",
                                        f"{name}; use a comma, colon, period or hyphen"))
        for label, pattern in SECRET_PATTERNS:
            for m in pattern.finditer(text):
                failures.append(Failure("secrets", f"{rel}:{_line(text, m.start())}",
                                        f"looks like a {label}; remove it and rotate it"))
        if rel.startswith(".github/workflows/"):
            for number, line in enumerate(text.splitlines(), 1):
                if UNVERIFIED_SHA in line:
                    failures.append(Failure("actions", f"{rel}:{number}",
                                            "action SHA not verified; verify it against the "
                                            "action's repository and remove the mark"))
    return failures


def check_identity(root: Path) -> list[Failure]:
    failures = []
    try:
        project = json.loads((root / "project.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [Failure("template", "project.json", f"cannot be read: {exc}")]
    name, url = project.get("repo_name", ""), project.get("repo_url", "")
    if name == TEMPLATE_NAME or url.rstrip("/").endswith("/" + TEMPLATE_NAME):
        failures.append(Failure("template", "project.json",
                                "still names the template; set repo_name, repo_url, year and "
                                "description for this repo"))
    if url != f"https://github.com/ASM-21/{name}":
        failures.append(Failure("template", "project.json",
                                f"repo_url {url!r} does not match repo_name {name!r}"))
    cff = root / "CITATION.cff"
    if cff.is_file():
        text = cff.read_text(encoding="utf-8")
        if not re.search(rf"^title: \"?{re.escape(name)}\"?\s*$", text, re.M):
            failures.append(Failure("template", "CITATION.cff",
                                    f"title does not match repo_name {name!r}"))
        if not re.search(rf"^repository-code: \"?{re.escape(url)}\"?\s*$", text, re.M):
            failures.append(Failure("template", "CITATION.cff",
                                    f"repository-code does not match repo_url {url!r}"))
    return failures


def check_authors(root: Path, allowed: list[str]) -> list[Failure]:
    if not is_git_repo(root):
        return [Failure("authors", ".", "not a git repository, so commit authors cannot be "
                        "checked; run ship-check in the repo checkout")]
    result = subprocess.run(["git", "log", "--format=%H %ae"], cwd=root, capture_output=True,
                            text=True, check=False)
    if result.returncode != 0 or not result.stdout.strip():
        return [Failure("authors", ".", "no commits yet")]
    failures = []
    for line in result.stdout.splitlines():
        sha, _, email = line.partition(" ")
        if email not in allowed:
            failures.append(Failure("authors", sha[:12],
                                    f"author address {email!r} is not allowed; see "
                                    "CLAUDE.md section 1"))
    return failures


def check_site(root: Path) -> list[Failure]:
    site = root / "site"
    if not site.is_dir():
        return []
    allow = load_allowlist(root / "tools" / "site_offline_allow.txt")
    return [Failure("site", f"{f.path}:{f.line}", f"{f.kind}: {f.url}")
            for f in scan_site(site, allow, root)]


def run(root: Path, config: dict) -> list[Failure]:
    failures = []
    if (root / "template_demo").exists():
        failures.append(Failure("template", "template_demo/",
                                "demo folder still present; delete it in M1"))
    failures += check_files(root, list_files(root), config)
    failures += check_identity(root)
    failures += check_site(root)
    failures += check_authors(root, list(config["allowed_author_emails"]))
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fail if the repo is not ready to ship (see the module docstring).",
        epilog=(
            "examples:\n"
            "  python tools/ship_check.py\n"
            "  python tools/ship_check.py --config tools/ship_check.toml\n"
            "exit codes: 0 ready, 1 a check failed, 2 bad config"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    config_path = args.config or root / "tools" / "ship_check.toml"
    try:
        config = load_config(config_path)
    except (OSError, ValueError, tomllib.TOMLDecodeError) as exc:
        print(f"error: bad ship-check config: {exc}", file=sys.stderr)
        return 2
    failures = run(root, config)
    if failures:
        for failure in failures:
            print(failure, file=sys.stderr)
        checks = sorted({f.check for f in failures})
        print(f"ship-check: {len(failures)} problem(s) in: {', '.join(checks)}. "
              "What to do: fix each line above (docs/MAINTAINING.md explains each check).",
              file=sys.stderr)
        return 1
    print("ship-check: ok, ready to ship")
    return 0


if __name__ == "__main__":
    sys.exit(main())
