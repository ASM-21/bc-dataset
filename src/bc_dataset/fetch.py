"""Get BCData version folders onto disk.

Sources:
  github-mirror  https://github.com/fieryhenry/BCData, the GitHub copy. Stale:
                 its README says new data now lives on Forgejo. Read with one
                 blobless, sparse `git clone` per run (only DataLocal/ and
                 resLocal/ of the folders named in latest.txt).
  forgejo        https://git.battlecatsmodding.org/fieryhenry/BCData, the live
                 upstream. Disabled (decisions D-2, D-38): its robots.txt bars
                 the web paths for raw files and downloads (not git fetches),
                 the maintainer has not been asked, and its layout is not
                 verified (docs/OPEN_QUESTIONS.md OQ-1, OQ-2). Even when enabled with
                 BC_DATASET_FORGEJO_ENABLED=1 this only lists refs with
                 `git ls-remote`; building from it needs a verified layout first.

The result is a folder with one <version><region> subfolder per region and a
fetch_manifest.json that records the source, commit and retrieval time.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
from pathlib import Path
from typing import Any

from . import rawio

MIRROR_REPO = "https://github.com/fieryhenry/BCData"
MIRROR_NAME = "BCData (fieryhenry), GitHub copy"
FORGEJO_REPO = "https://git.battlecatsmodding.org/fieryhenry/BCData"
USER_AGENT = "bc-dataset (+https://github.com/ASM-21/bc-dataset)"


class FetchError(Exception):
    pass


def _git(args: list[str], cwd: Path | None = None) -> str:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0",
               GIT_HTTP_USER_AGENT=USER_AGENT)
    proc = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True,
                          timeout=900, check=False)
    if proc.returncode != 0:
        raise FetchError(f"git {' '.join(args[:2])} failed: {proc.stderr.strip()[:300]}")
    return proc.stdout


def remote_head(repo: str = MIRROR_REPO) -> str:
    out = _git(["ls-remote", repo, "HEAD"])
    if not out.strip():
        raise FetchError(f"{repo}: ls-remote returned no HEAD")
    return out.split()[0]


def now_utc() -> str:
    return dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def fetch_mirror(dest: Path, commit: str, regions: list[str] | None = None) -> dict[str, Any]:
    """Clone the folders named in latest.txt at `commit` into dest/checkout."""
    checkout = dest / "checkout"
    if checkout.exists():
        raise FetchError(f"{checkout} already exists; use an empty folder")
    dest.mkdir(parents=True, exist_ok=True)
    _git(["clone", "--quiet", "--filter=blob:none", "--no-checkout", MIRROR_REPO, str(checkout)])
    _git(["sparse-checkout", "set", "--no-cone", "/latest.txt"], cwd=checkout)
    _git(["checkout", "--quiet", commit], cwd=checkout)
    folders = []
    for line in (checkout / "latest.txt").read_text(encoding="utf-8").split():
        parsed = rawio.parse_folder_name(line.strip())
        if parsed and (regions is None or parsed[1] in regions):
            folders.append(line.strip())
    if not folders:
        raise FetchError("latest.txt names no <version><region> folder")
    patterns = ["/latest.txt"] + [f"/{f}/{sub}/" for f in folders for sub in ("DataLocal",
                                                                              "resLocal")]
    _git(["sparse-checkout", "set", "--no-cone", *patterns], cwd=checkout)
    resolved = _git(["rev-parse", "HEAD"], cwd=checkout).strip()
    manifest = {"source_name": MIRROR_NAME, "source_repo": MIRROR_REPO,
                "source_commit": resolved, "retrieved_utc": now_utc(),
                "folders": sorted(folders), "root": "checkout"}
    (dest / "fetch_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True)
                                              + "\n", encoding="utf-8")
    return manifest


def forgejo_probe() -> str:
    if os.environ.get("BC_DATASET_FORGEJO_ENABLED") != "1":
        raise FetchError(
            "the Forgejo source is disabled until Andrew decides how to fetch it (decisions D-2, "
            "D-38): its robots.txt bars the web paths for raw files and downloads, though not git "
            "fetches, and its maintainer has not been asked yet. Build from the GitHub mirror, or "
            "see docs/MAINTAINING.md before enabling it.")
    return _git(["ls-remote", "--tags", FORGEJO_REPO])


def load_manifest(input_dir: Path) -> dict[str, Any]:
    path = input_dir / "fetch_manifest.json"
    if not path.is_file():
        raise FetchError(f"{input_dir} has no fetch_manifest.json; run `bc-dataset fetch` first")
    return json.loads(path.read_text(encoding="utf-8"))
