"""A small, polite HTTP client built on the standard library.

What "polite" means here (CLAUDE.md section 3):
- A User-Agent that names this repo and its URL (read from project.json).
- A timeout on every request.
- Retries only for network errors and HTTP 5xx, with exponential backoff
  (base * 2**attempt seconds, capped).
- HTTP 403 and 429 stop immediately with StopFetching. No retry.
- ETag and Last-Modified are stored in an on-disk cache and sent back as
  If-None-Match and If-Modified-Since. A 304 answer returns the cached body.
- One fetch per URL per run: a second get() of the same URL on the same
  client raises DuplicateFetch. Create one client per run and reuse it.
- Offline mode (offline=True, or the environment variable BC_OFFLINE=1)
  never touches the network. It serves a URL only if it maps to a fixture
  file, and raises OfflineError otherwise.

Use it from code:

    from tools.polite_http import PoliteClient
    client = PoliteClient()
    page = client.get("https://raw.githubusercontent.com/owner/repo/<sha>/file.txt")
    text = page.text()

A fixture map is a JSON object {url: path}, with paths relative to the map
file's folder. Pass it as fixture_map=Path(...) or set BC_HTTP_FIXTURES.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.message import Message
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent


class FetchError(Exception):
    """The resource could not be fetched."""


class StopFetching(FetchError):
    """The server said 403 or 429. Stop this run instead of retrying."""


class DuplicateFetch(FetchError):
    """The same URL was requested twice in one run."""


class OfflineError(FetchError):
    """Offline mode is on and the URL has no fixture."""


@dataclass
class Response:
    url: str
    status: int
    body: bytes
    headers: dict[str, str] = field(default_factory=dict)
    from_cache: bool = False
    from_fixture: bool = False

    def text(self, encoding: str = "utf-8") -> str:
        return self.body.decode(encoding)

    def json(self):
        return json.loads(self.body.decode("utf-8"))


def default_user_agent(root: Path = ROOT) -> str:
    try:
        project = json.loads((root / "project.json").read_text(encoding="utf-8"))
        name, url = project["repo_name"], project["repo_url"]
    except (OSError, ValueError, KeyError) as exc:
        raise FetchError(
            f"cannot build a User-Agent: project.json needs repo_name and repo_url ({exc})"
        ) from exc
    py = f"{sys.version_info.major}.{sys.version_info.minor}"
    return f"{name} (+{url}) python-urllib/{py}"


def _truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


class PoliteClient:
    def __init__(
        self,
        *,
        root: Path = ROOT,
        user_agent: str | None = None,
        cache_dir: Path | None = None,
        timeout: float = 30.0,
        max_retries: int = 4,
        backoff_base: float = 1.0,
        backoff_cap: float = 60.0,
        offline: bool | None = None,
        fixture_map: Path | None = None,
        fixtures: dict[str, Path] | None = None,
        proxies: dict[str, str] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.user_agent = user_agent or default_user_agent(root)
        self.cache_dir = cache_dir or (root / ".cache" / "http")
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.backoff_cap = backoff_cap
        self.offline = _truthy(os.environ.get("BC_OFFLINE")) if offline is None else offline
        self.fixtures: dict[str, Path] = dict(fixtures or {})
        map_path = fixture_map or (
            Path(os.environ["BC_HTTP_FIXTURES"]) if os.environ.get("BC_HTTP_FIXTURES") else None
        )
        if map_path is not None:
            mapping = json.loads(Path(map_path).read_text(encoding="utf-8"))
            for url, rel_path in mapping.items():
                self.fixtures[url] = Path(map_path).parent / rel_path
        self.sleep = sleep
        handlers = [urllib.request.ProxyHandler(proxies)] if proxies is not None else []
        self._opener = urllib.request.build_opener(*handlers)
        self._seen: set[str] = set()

    # -- cache ---------------------------------------------------------------
    def _cache_paths(self, url: str) -> tuple[Path, Path]:
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{key}.body", self.cache_dir / f"{key}.json"

    def _read_cache(self, url: str) -> tuple[bytes, dict] | None:
        body_path, meta_path = self._cache_paths(url)
        if not (body_path.is_file() and meta_path.is_file()):
            return None
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("url") != url:
            return None
        return body_path.read_bytes(), meta

    def _write_cache(self, url: str, body: bytes, headers: Message) -> None:
        body_path, meta_path = self._cache_paths(url)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        meta = {
            "url": url,
            "etag": headers.get("ETag"),
            "last_modified": headers.get("Last-Modified"),
            "content_type": headers.get("Content-Type"),
            "fetched_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        for path, data in ((body_path, body),
                           (meta_path, (json.dumps(meta, sort_keys=True) + "\n").encode())):
            fd, tmp = tempfile.mkstemp(dir=self.cache_dir)
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            os.replace(tmp, path)

    # -- fetching ------------------------------------------------------------
    def backoff_delay(self, attempt: int) -> float:
        return min(self.backoff_cap, self.backoff_base * (2**attempt))

    def get(self, url: str) -> Response:
        scheme = urlsplit(url).scheme
        if scheme not in ("http", "https"):
            raise FetchError(f"{url}: only http and https URLs are allowed")
        if url in self._seen:
            raise DuplicateFetch(
                f"{url} was already fetched in this run; keep the first response instead of "
                "fetching again"
            )
        self._seen.add(url)

        if self.offline:
            fixture = self.fixtures.get(url)
            if fixture is None:
                raise OfflineError(
                    f"offline mode: no fixture for {url}. Add it to the fixture map or turn "
                    "offline mode off."
                )
            return Response(url, 200, Path(fixture).read_bytes(), from_fixture=True)

        cached = self._read_cache(url)
        headers = {"User-Agent": self.user_agent, "Accept-Encoding": "identity"}
        if cached:
            if cached[1].get("etag"):
                headers["If-None-Match"] = cached[1]["etag"]
            if cached[1].get("last_modified"):
                headers["If-Modified-Since"] = cached[1]["last_modified"]

        attempt = 0
        while True:
            # Scheme checked above: only http and https reach this line.
            request = urllib.request.Request(url, headers=headers, method="GET")  # noqa: S310
            reason: str
            try:
                with self._opener.open(request, timeout=self.timeout) as resp:
                    body = resp.read()
                    self._write_cache(url, body, resp.headers)
                    return Response(url, resp.status, body, dict(resp.headers.items()))
            except urllib.error.HTTPError as exc:
                if exc.code == 304 and cached:
                    return Response(url, 200, cached[0], dict(exc.headers.items()),
                                    from_cache=True)
                if exc.code in (403, 429):
                    retry_after = exc.headers.get("Retry-After") if exc.headers else None
                    hint = f" (Retry-After: {retry_after})" if retry_after else ""
                    raise StopFetching(
                        f"{url}: HTTP {exc.code}{hint}. The server refused or rate-limited "
                        "this client, so the run stops here without retrying."
                    ) from exc
                if not 500 <= exc.code < 600:
                    raise FetchError(f"{url}: HTTP {exc.code} {exc.reason}") from exc
                reason = f"HTTP {exc.code}"
            except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
                reason = f"network error: {getattr(exc, 'reason', exc)}"
            if attempt >= self.max_retries:
                raise FetchError(f"{url}: gave up after {attempt + 1} attempt(s); last {reason}")
            self.sleep(self.backoff_delay(attempt))
            attempt += 1
