"""Get BCData version folders onto disk.

Sources:
  forgejo        https://git.battlecatsmodding.org/fieryhenry/BCData, the live
                 upstream. Its maintainer agreed to automated fetches on
                 2026-11-09 (docs/DECISIONS.md D-57, D-58). Read by git only:
                 one shallow, blobless fetch of one commit, then a sparse
                 checkout of only the raw files the parser reads, in only the
                 version folders the run needs. Versions are found from the
                 git tree (the folder names under game_data/<region>/), never
                 from latest.txt. No web path is used (no raw, archive, API or
                 release URL; its robots.txt disallows those).
  github-mirror  https://github.com/fieryhenry/BCData, the GitHub copy. Stale:
                 its README says new data now lives on Forgejo. Kept for
                 fixtures and history. Read with one blobless, sparse
                 `git clone` per run (only DataLocal/ and resLocal/ of the
                 folders named in latest.txt).

The result is a folder with a fetch_manifest.json that records the source,
commit and retrieval time, the folder names (`<version><region>`, for example
15.6.1en) and, for the Forgejo layout, where each folder sits inside the
checkout (`folder_paths`).

Politeness (CLAUDE.md section 3): the User-Agent names this repo, there is one
fetch of the commit and its trees and one batched fetch of the checked-out
files per run, git is told not to fetch anything else lazily, nothing is
retried, and an HTTP 403 or 429 stops the run at once (StopFetching).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

from . import rawio

MIRROR_REPO = "https://github.com/fieryhenry/BCData"
MIRROR_NAME = "BCData (fieryhenry), GitHub copy"
FORGEJO_REPO = "https://git.battlecatsmodding.org/fieryhenry/BCData"
FORGEJO_NAME = "BCData (fieryhenry), Forgejo"
USER_AGENT = "bc-dataset (+https://github.com/ASM-21/bc-dataset)"
FORGEJO_DATA_DIR = "game_data"
SELECTIONS = ("newest", "all")
# git prints these when the server answers 403 or 429 over HTTP.
_REFUSED = re.compile(r"(returned error|HTTP)[: ]+(403|429)\b")
# A full commit id, or HEAD.
_COMMIT = re.compile(r"^(HEAD|[0-9a-f]{40})$")


class FetchError(Exception):
    pass


class StopFetching(FetchError):
    """The upstream answered HTTP 403 or 429: stop, do not retry (CLAUDE.md section 3)."""


def _git(args: list[str], cwd: Path | None = None, lazy_fetch: bool = False) -> str:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_HTTP_USER_AGENT=USER_AGENT)
    if not lazy_fetch:
        # git 2.44 and later: never fetch a missing object behind our back.
        env["GIT_NO_LAZY_FETCH"] = "1"
    proc = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True,
                          timeout=1800, check=False)
    if proc.returncode != 0:
        stderr = proc.stderr.strip()
        match = _REFUSED.search(stderr)
        if match:
            raise StopFetching(
                f"the upstream answered HTTP {match.group(2)} to git {args[0]}; stopped without "
                "retrying (CLAUDE.md section 3). Wait before the next run, and check the "
                "maintainer's notes if it repeats")
        raise FetchError(f"git {' '.join(args[:2])} failed: {stderr[:300]}")
    return proc.stdout


def remote_head(repo: str = MIRROR_REPO) -> str:
    out = _git(["ls-remote", repo, "HEAD"])
    if not out.strip():
        raise FetchError(f"{repo}: ls-remote returned no HEAD")
    return out.split()[0]


def now_utc() -> str:
    return dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _write_manifest(dest: Path, manifest: dict[str, Any]) -> None:
    (dest / "fetch_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True)
                                              + "\n", encoding="utf-8")


def _empty_checkout(dest: Path) -> Path:
    checkout = dest / "checkout"
    if checkout.exists():
        raise FetchError(f"{checkout} already exists; use an empty folder")
    dest.mkdir(parents=True, exist_ok=True)
    return checkout


def fetch_mirror(dest: Path, commit: str, regions: list[str] | None = None) -> dict[str, Any]:
    """Clone the folders named in latest.txt at `commit` into dest/checkout."""
    checkout = _empty_checkout(dest)
    _git(["clone", "--quiet", "--filter=blob:none", "--no-checkout", MIRROR_REPO, str(checkout)])
    _git(["sparse-checkout", "set", "--no-cone", "/latest.txt"], cwd=checkout)
    _git(["checkout", "--quiet", commit], cwd=checkout, lazy_fetch=True)
    folders = []
    for line in (checkout / "latest.txt").read_text(encoding="utf-8").split():
        parsed = rawio.parse_folder_name(line.strip())
        if parsed and (regions is None or parsed[1] in regions):
            folders.append(line.strip())
    if not folders:
        raise FetchError("latest.txt names no <version><region> folder")
    patterns = ["/latest.txt"] + [f"/{f}/{sub}/" for f in folders for sub in ("DataLocal",
                                                                              "resLocal")]
    _git(["sparse-checkout", "set", "--no-cone", *patterns], cwd=checkout, lazy_fetch=True)
    resolved = _git(["rev-parse", "HEAD"], cwd=checkout).strip()
    manifest = {"source_name": MIRROR_NAME, "source_repo": MIRROR_REPO,
                "source_commit": resolved, "retrieved_utc": now_utc(),
                "folders": sorted(folders), "root": "checkout"}
    _write_manifest(dest, manifest)
    return manifest


def is_version(name: str) -> bool:
    return re.fullmatch(r"\d+(?:\.\d+)+", name) is not None


def versions_in_tree(checkout: Path, commit: str, region: str) -> list[str]:
    """Version folder names under game_data/<region>/ at `commit`, oldest first.

    Read from the git tree objects already fetched; this reads no file and makes no request.
    Names that are not versions (digits and dots) are left out.
    """
    out = _git(["ls-tree", "--name-only", commit, f"{FORGEJO_DATA_DIR}/{region}/"], cwd=checkout)
    names = [line.rsplit("/", 1)[-1] for line in out.splitlines() if line.strip()]
    return sorted((n for n in names if is_version(n)), key=rawio.version_key)


def select_versions(available: list[str], selection: str, min_version: str | None
                    ) -> list[str]:
    """The versions a run needs: the newest one, or all from min_version on."""
    if selection not in SELECTIONS:
        raise FetchError(f"unknown selection {selection!r}; use one of {', '.join(SELECTIONS)}")
    floor = rawio.version_key(min_version) if min_version else ()
    chosen = [v for v in available if rawio.version_key(v) >= floor]
    if selection == "newest":
        chosen = chosen[-1:]
    return chosen


def sparse_patterns(folder_path: str, region: str) -> list[str]:
    """Non-cone sparse-checkout patterns for the files the parser reads in one version folder."""
    lang = rawio.REGION_LANG[region]
    return [f"/{folder_path}/{sub}/{pattern.format(lang=lang)}"
            for sub, pattern in rawio.PARSER_FILES]


def fetch_forgejo(dest: Path, commit: str = "HEAD", regions: list[str] | None = None,
                  selection: str = "newest", min_version: str | None = None,
                  repo: str = FORGEJO_REPO) -> dict[str, Any]:
    """Fetch the parser's files of the chosen version folders from BCData on Forgejo.

    One shallow, blobless fetch of `commit` (HEAD by default) brings the commit and its trees;
    the version folders are listed from those trees; one sparse checkout then fetches, in one
    batch, only the files in rawio.PARSER_FILES of the chosen folders.
    """
    if not _COMMIT.match(commit):
        raise FetchError(f"--commit must be HEAD or a full 40-character commit id, not {commit!r}")
    if min_version is not None and not is_version(min_version):
        raise FetchError(f"--min-version {min_version!r} is not a version such as 14.7.0")
    regions = sorted(regions or rawio.REGION_LANG)
    checkout = _empty_checkout(dest)
    _git(["init", "--quiet", str(checkout)])
    for key, value in (("remote.origin.url", repo), ("remote.origin.promisor", "true"),
                       ("remote.origin.partialclonefilter", "blob:none"),
                       ("core.sparseCheckout", "true")):
        _git(["config", key, value], cwd=checkout)
    _git(["fetch", "--quiet", "--no-tags", "--filter=blob:none", "--depth", "1", "origin",
          commit], cwd=checkout)
    resolved = _git(["rev-parse", "FETCH_HEAD^{commit}"], cwd=checkout).strip()

    folder_paths: dict[str, str] = {}
    available: dict[str, list[str]] = {}
    for region in regions:
        available[region] = versions_in_tree(checkout, resolved, region)
        chosen = select_versions(available[region], selection, min_version)
        if not chosen:
            raise FetchError(f"{FORGEJO_DATA_DIR}/{region}/ at {resolved[:12]} has no version "
                             f"folder{' from ' + min_version + ' on' if min_version else ''}")
        for version in chosen:
            folder_paths[f"{version}{region}"] = f"{FORGEJO_DATA_DIR}/{region}/{version}"

    patterns = []
    for name, path in sorted(folder_paths.items()):
        patterns += sparse_patterns(path, rawio.parse_folder_name(name)[1])
    _git(["sparse-checkout", "set", "--no-cone", *patterns], cwd=checkout)
    _git(["checkout", "--quiet", resolved], cwd=checkout, lazy_fetch=True)
    for path in folder_paths.values():
        if not (checkout / path / "DataLocal").is_dir():
            raise FetchError(f"{path} has no DataLocal folder at {resolved[:12]}; the layout "
                             "may have changed (docs/LIVE_DATA.md)")
    manifest = {"source_name": FORGEJO_NAME, "source_repo": repo, "source_commit": resolved,
                "retrieved_utc": now_utc(), "root": "checkout",
                "folders": sorted(folder_paths, key=_folder_sort),
                "folder_paths": dict(sorted(folder_paths.items())),
                "versions_available": available, "selection": selection,
                "min_version": min_version}
    _write_manifest(dest, manifest)
    return manifest


def _folder_sort(name: str) -> tuple[str, tuple[int, ...]]:
    version, region = rawio.parse_folder_name(name)
    return region, rawio.version_key(version)


def load_manifest(input_dir: Path) -> dict[str, Any]:
    path = input_dir / "fetch_manifest.json"
    if not path.is_file():
        raise FetchError(f"{input_dir} has no fetch_manifest.json; run `bc-dataset fetch` first")
    return json.loads(path.read_text(encoding="utf-8"))


def folder_path(input_dir: Path, manifest: dict[str, Any], name: str) -> Path:
    """Where the version folder `name` (for example 15.6.1en) sits on disk."""
    root = input_dir / manifest.get("root", ".")
    return root / manifest.get("folder_paths", {}).get(name, name)
