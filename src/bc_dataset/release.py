"""Package a validated build as release assets and describe them in LATEST.json.

One release per region and game version, tag "<region>-<version>" (for example
en-14.7.0), with two assets:
  bc-dataset-<region>-<version>.zip   CSV, Parquet and JSON of every table,
                                      registry/columns.yml, the data dictionary,
                                      PROVENANCE.json and README.txt
  SHA256SUMS                          sha256 of the zip

Zip entries are sorted, stored without compression (so the bytes do not depend
on the zlib build), and carry a fixed timestamp (1980-01-01) and fixed
permissions, so the same build gives the same zip bytes. Parquet files inside
are already compressed.

Publishing is off: this module only writes files. The workflow uploads them
with `gh release` only when the repository variable BC_DATASET_PUBLISH is
"true" (decision D-3 in docs/DECISIONS.md).
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any

from . import writers
from .output import NON_AFFILIATION
from .tables import SCHEMA_VERSION

ROOT = Path(__file__).resolve().parents[2]
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
REPO_URL = "https://github.com/ASM-21/bc-dataset"

# fieryhenry's suggested credit for BCData (his message of 2026-11-09, docs/DECISIONS.md D-57).
CREDIT = ("game data sourced from [BCData](https://git.battlecatsmodding.org/fieryhenry/BCData) "
          "which is hosted by [fieryhenry](https://codeberg.org/fieryhenry)")

README_TXT = """bc-dataset {region} {version}

Interpreted Battle Cats data tables for region {region}, game version {version}.
Each table is here as CSV (csv/), Parquet (parquet/) and JSON (json/).
Column meanings, sources and statuses: _columns table, registry/columns.yml and
DATA_DICTIONARY.md. Where the data came from: PROVENANCE.json and _versions.

Home: {repo}
Credit, in the words BCData's maintainer suggested:
{credit}.
Column meanings learned from Battle Cats Ultimate and the nyanko crate.
Values compared with battlecatsinfo as a consistency check (not a second
source).

{notice}
"""


def tag_for(region: str, version: str) -> str:
    return f"{region}-{version}"


def asset_name(region: str, version: str) -> str:
    return f"bc-dataset-{region}-{version}.zip"


def _add(zf: zipfile.ZipFile, arcname: str, data: bytes) -> None:
    info = zipfile.ZipInfo(arcname, date_time=FIXED_TIME)
    info.compress_type = zipfile.ZIP_STORED
    info.external_attr = 0o644 << 16
    info.create_system = 3
    zf.writestr(info, data, compress_type=zipfile.ZIP_STORED)


def package(region_dir: Path, dist: Path, registry_path: Path, dictionary_path: Path
            ) -> dict[str, Any]:
    region, version = region_dir.name.split("-", 1)
    out = dist / tag_for(region, version)
    out.mkdir(parents=True, exist_ok=True)
    zip_path = out / asset_name(region, version)
    files: list[tuple[str, bytes]] = []
    for sub in ("csv", "json", "parquet"):
        for path in sorted((region_dir / sub).iterdir()):
            files.append((f"{sub}/{path.name}", path.read_bytes()))
    files.append(("PROVENANCE.json", (region_dir / "PROVENANCE.json").read_bytes()))
    files.append(("registry/columns.yml", registry_path.read_bytes()))
    files.append(("DATA_DICTIONARY.md", dictionary_path.read_bytes()))
    files.append(("README.txt", README_TXT.format(region=region, version=version, repo=REPO_URL,
                                                  credit=CREDIT,
                                                  notice=NON_AFFILIATION).encode("utf-8")))
    files.sort()
    tmp = zip_path.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w") as zf:
        for arcname, data in files:
            _add(zf, arcname, data)
    tmp.replace(zip_path)
    sha = writers.sha256_file(zip_path)
    (out / "SHA256SUMS").write_text(f"{sha}  {zip_path.name}\n", encoding="utf-8")
    provenance = json.loads((region_dir / "PROVENANCE.json").read_text(encoding="utf-8"))
    return {"region": region, "game_version": version, "tag": tag_for(region, version),
            "asset_name": zip_path.name, "asset_sha256": sha,
            "source_commit": provenance["source"]["source_commit"],
            "source_repo": provenance["source"]["source_repo"],
            "zip_path": str(zip_path)}


def latest_json(entries: list[dict[str, Any]], published: bool,
                previous: dict[str, Any] | None = None) -> dict[str, Any]:
    """LATEST.json content. Regions not rebuilt keep their previous entry.

    A published release is never replaced (the workflow skips a tag that
    exists), so an entry already marked published for the same tag is kept as
    it is. A rebuild of the same tag has a new retrieval time inside
    PROVENANCE.json and _versions, so its zip hash differs from the published
    asset; writing that hash would make bcds.py reject the real download.
    """
    regions: dict[str, Any] = dict((previous or {}).get("regions", {}))
    for e in entries:
        prev = regions.get(e["region"])
        if prev and prev.get("published") and prev.get("tag") == e["tag"]:
            continue
        regions[e["region"]] = {
            "game_version": e["game_version"],
            "tag": e["tag"],
            "asset_name": e["asset_name"],
            "asset_sha256": e["asset_sha256"],
            "asset_url": (f"{REPO_URL}/releases/download/{e['tag']}/{e['asset_name']}"
                          if published else None),
            "published": published,
            "source_repo": e["source_repo"],
            "source_commit": e["source_commit"],
        }
    return {
        "schema_version": SCHEMA_VERSION,
        "dataset_repo": REPO_URL,
        "note": ("asset_url is null for a region whose release is not published (decision D-3). "
                 "The sha256 is that of the zip built in the same run; the zip includes the "
                 "retrieval time, so a later rebuild of the same source has a different hash. A "
                 "published release is never replaced, and its entry is kept."),
        "regions": dict(sorted(regions.items())),
    }
