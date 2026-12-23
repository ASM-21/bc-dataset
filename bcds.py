"""bcds.py: load bc-dataset tables from a GitHub release, checking the SHA-256.

Copy this one file into your project. Standard library only; pandas is used
when you ask for a DataFrame.

    import bcds
    rows = bcds.load("unit_form_stats", region="en")          # list of dicts
    df = bcds.load("unit_form_stats", region="en", as_pandas=True)

The zip is cached in ~/.cache/bc-dataset and re-checked against the hash in
LATEST.json every time. A region whose asset_url in LATEST.json is null (no
release published for it) makes load() raise NotPublished.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path

LATEST_URL = "https://raw.githubusercontent.com/ASM-21/bc-dataset/main/LATEST.json"
USER_AGENT = "bcds.py (+https://github.com/ASM-21/bc-dataset)"
CACHE = Path.home() / ".cache" / "bc-dataset"


class NotPublished(Exception):
    """LATEST.json has no download URL for this region yet."""


class HashMismatch(Exception):
    """The downloaded zip does not have the SHA-256 listed in LATEST.json."""


def _get(url: str) -> bytes:
    if not url.startswith(("https://", "file://")):
        raise ValueError(f"refusing URL {url!r}: only https:// and file:// are allowed")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})  # noqa: S310
    with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 (scheme checked)
        return response.read()


def latest(url: str = LATEST_URL) -> dict:
    return json.loads(_get(url).decode("utf-8"))


def zip_path(region: str = "en", latest_doc: dict | None = None, cache: Path = CACHE) -> Path:
    entry = (latest_doc or latest())["regions"][region]
    if not entry.get("asset_url"):
        raise NotPublished(f"no published release for region {region!r} yet")
    path = cache / entry["asset_name"]
    if not path.is_file() or _sha256(path) != entry["asset_sha256"]:
        data = _get(entry["asset_url"])
        if hashlib.sha256(data).hexdigest() != entry["asset_sha256"]:
            raise HashMismatch(f"{entry['asset_name']}: SHA-256 differs from LATEST.json")
        cache.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return path


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(table: str, region: str = "en", as_pandas: bool = False,
         latest_doc: dict | None = None, cache: Path = CACHE):
    """Rows of one table. Values are strings, as in the CSV; empty means null."""
    path = zip_path(region, latest_doc, cache)
    with zipfile.ZipFile(path) as zf:
        if as_pandas:
            import pandas as pd

            return pd.read_parquet(io.BytesIO(zf.read(f"parquet/{table}.parquet")))
        text = zf.read(f"csv/{table}.csv").decode("utf-8")
    return list(csv.DictReader(io.StringIO(text)))
