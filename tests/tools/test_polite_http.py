import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from tools import polite_http
from tools.polite_http import (
    DuplicateFetch,
    FetchError,
    OfflineError,
    PoliteClient,
    StopFetching,
)


class Handler(BaseHTTPRequestHandler):
    hits: dict[str, int] = {}
    seen_headers: dict[str, dict[str, str]] = {}

    def log_message(self, *args):  # keep test output quiet
        pass

    def _send(self, code, body=b"", headers=None):
        self.send_response(code)
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path
        Handler.hits[path] = Handler.hits.get(path, 0) + 1
        Handler.seen_headers[path] = dict(self.headers.items())
        n = Handler.hits[path]
        if path.startswith("/etag"):
            if self.headers.get("If-None-Match") == '"v1"':
                return self._send(304, headers={"ETag": '"v1"'})
            return self._send(200, b"etag body", {"ETag": '"v1"'})
        if path.startswith("/lastmod"):
            stamp = "Wed, 01 Jan 2025 00:00:00 GMT"
            if self.headers.get("If-Modified-Since") == stamp:
                return self._send(304)
            return self._send(200, b"lastmod body", {"Last-Modified": stamp})
        if path == "/forbidden":
            return self._send(403, b"no")
        if path == "/ratelimited":
            return self._send(429, b"slow down", {"Retry-After": "120"})
        if path == "/flaky":
            return self._send(503) if n <= 2 else self._send(200, b"finally")
        if path == "/broken":
            return self._send(500)
        if path == "/missing":
            return self._send(404)
        if path == "/slow":
            time.sleep(0.5)
            try:
                return self._send(200, b"late")
            except (BrokenPipeError, ConnectionResetError):
                return None  # the client already gave up, which is the point
        return self._send(200, b"ok")


@pytest.fixture
def server():
    Handler.hits = {}
    Handler.seen_headers = {}
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=srv.serve_forever, args=(0.05,), daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


@pytest.fixture
def project_root(tmp_path):
    (tmp_path / "project.json").write_text(json.dumps(
        {"repo_name": "SYNTHETIC-repo", "repo_url": "https://github.com/ASM-21/SYNTHETIC-repo"}),
        "utf-8")
    return tmp_path


def client(root, **kwargs):
    sleeps: list[float] = []
    kwargs.setdefault("sleep", sleeps.append)
    c = PoliteClient(root=root, proxies={}, timeout=5, offline=False, **kwargs)
    c.sleeps = sleeps
    return c


def test_user_agent_contains_repo_url(server, project_root):
    c = client(project_root)
    c.get(server + "/plain")
    ua = Handler.seen_headers["/plain"]["User-Agent"]
    assert "https://github.com/ASM-21/SYNTHETIC-repo" in ua
    assert ua.startswith("SYNTHETIC-repo ")


def test_missing_project_json_is_an_error(tmp_path):
    with pytest.raises(FetchError, match="project.json"):
        polite_http.default_user_agent(tmp_path)


def test_etag_conditional_request_uses_cache(server, project_root):
    first = client(project_root).get(server + "/etag")
    assert first.body == b"etag body" and not first.from_cache
    second = client(project_root).get(server + "/etag")  # a new run, same cache
    assert second.body == b"etag body" and second.from_cache
    assert Handler.seen_headers["/etag"]["If-None-Match"] == '"v1"'


def test_last_modified_conditional_request(server, project_root):
    client(project_root).get(server + "/lastmod")
    again = client(project_root).get(server + "/lastmod")
    assert again.from_cache and again.text() == "lastmod body"
    assert "If-Modified-Since" in Handler.seen_headers["/lastmod"]


def test_same_url_twice_in_one_run_is_refused(server, project_root):
    c = client(project_root)
    c.get(server + "/plain")
    with pytest.raises(DuplicateFetch):
        c.get(server + "/plain")
    assert Handler.hits["/plain"] == 1


@pytest.mark.parametrize("path", ["/forbidden", "/ratelimited"])
def test_403_and_429_stop_without_retry(server, project_root, path):
    c = client(project_root)
    with pytest.raises(StopFetching, match="without retrying"):
        c.get(server + path)
    assert Handler.hits[path] == 1
    assert c.sleeps == []


def test_retry_after_is_reported(server, project_root):
    with pytest.raises(StopFetching, match="Retry-After: 120"):
        client(project_root).get(server + "/ratelimited")


def test_5xx_retries_with_exponential_backoff(server, project_root):
    c = client(project_root, backoff_base=0.5)
    assert c.get(server + "/flaky").text() == "finally"
    assert Handler.hits["/flaky"] == 3
    assert c.sleeps == [0.5, 1.0]


def test_backoff_is_capped_and_gives_up(server, project_root):
    c = client(project_root, max_retries=5, backoff_base=1.0, backoff_cap=4.0)
    with pytest.raises(FetchError, match="gave up after 6 attempt"):
        c.get(server + "/broken")
    assert c.sleeps == [1.0, 2.0, 4.0, 4.0, 4.0]
    assert Handler.hits["/broken"] == 6


def test_404_fails_without_retry(server, project_root):
    c = client(project_root)
    with pytest.raises(FetchError, match="HTTP 404"):
        c.get(server + "/missing")
    assert Handler.hits["/missing"] == 1


def test_timeout_is_retried_then_fails(server, project_root):
    c = PoliteClient(root=project_root, proxies={}, timeout=0.2, max_retries=1,
                     offline=False, sleep=lambda s: None)
    with pytest.raises(FetchError, match="network error"):
        c.get(server + "/slow")


def test_offline_mode_uses_fixtures_and_refuses_others(project_root, server):
    fixture_dir = project_root / "fixtures"
    fixture_dir.mkdir()
    (fixture_dir / "SYNTHETIC_page.txt").write_bytes(b"from fixture")
    fixture_map = fixture_dir / "MAP.json"
    fixture_map.write_text(json.dumps({"https://example.invalid/a": "SYNTHETIC_page.txt"}),
                           "utf-8")
    c = PoliteClient(root=project_root, offline=True, fixture_map=fixture_map)
    page = c.get("https://example.invalid/a")
    assert page.body == b"from fixture" and page.from_fixture
    with pytest.raises(OfflineError):
        c.get(server + "/plain")
    assert "/plain" not in Handler.hits  # no network touched


def test_offline_mode_from_environment(project_root, monkeypatch):
    monkeypatch.setenv("BC_OFFLINE", "1")
    c = PoliteClient(root=project_root)
    with pytest.raises(OfflineError):
        c.get("https://example.invalid/b")


def test_only_http_schemes(project_root):
    with pytest.raises(FetchError, match="only http"):
        client(project_root).get("file:///etc/passwd")
