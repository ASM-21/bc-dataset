import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from tools import gh_issue

FIXTURES = Path(__file__).parent / "fixtures" / "gh_api"
ISSUES = json.loads((FIXTURES / "SYNTHETIC_issues.json").read_text("utf-8"))


class FakeAPI(gh_issue.GitHubAPI):
    """Answers from recorded-shape fixtures and records every call."""

    def __init__(self, pages: list[list[dict]]):
        super().__init__("ASM-21/SYNTHETIC-repo", "SYNTHETIC-token")
        self.pages = pages
        self.calls: list[tuple[str, str, dict | None]] = []

    def request(self, method, path, payload=None):
        self.calls.append((method, path, payload))
        if method == "GET":
            page = int(parse_qs(urlsplit(path).query)["page"][0])
            return self.pages[page - 1] if page <= len(self.pages) else []
        if method == "POST":
            return {"number": 99, **payload}
        return {"number": int(path.rsplit("/", 1)[1]), **payload}


def test_marker_and_body():
    body = gh_issue.build_body("schema:demo", "Text.\n\n<!-- failure-key:old -->\n")
    assert body == "Text.\n\n<!-- failure-key:schema:demo -->\n"
    assert body.count("failure-key") == 1


@pytest.mark.parametrize("key", ["", "has space", "-leading", "x" * 101, "a<b"])
def test_bad_keys_rejected(key):
    with pytest.raises(gh_issue.UsageError):
        gh_issue.marker(key)


def test_open_issue_with_key_is_updated_not_duplicated():
    p = gh_issue.plan(ISSUES, "schema:demo", "Schema check failed", "New details.")
    assert (p.action, p.number) == ("update", 3)  # the PR (#2) quoting the marker is ignored


def test_up_to_date_issue_is_left_alone():
    body = "Validation failed on an earlier run."
    p = gh_issue.plan(ISSUES, "schema:demo", "Schema check failed", body)
    assert p.action == "none"


def test_closed_issue_is_reopened_newest_first():
    p = gh_issue.plan(ISSUES, "fetch:upstream", "Upstream fetch failed", "Again.")
    assert (p.action, p.number) == ("reopen", 5)


def test_new_key_creates_issue():
    p = gh_issue.plan(ISSUES, "claims:readme", "Claims drifted", "Details.")
    assert p.action == "create" and p.number is None


def test_duplicates_are_reported_and_oldest_open_is_kept():
    dup = dict(ISSUES[2], number=7)
    p = gh_issue.plan([*ISSUES, dup], "schema:demo", "t", "b")
    assert p.number == 3 and p.duplicates == [7]


def test_apply_update_sends_one_patch():
    api = FakeAPI([ISSUES])
    msg = gh_issue.apply(api, "schema:demo", "Schema check failed", "New details.", [])
    assert msg == "updated issue #3 for key 'schema:demo'"
    writes = [c for c in api.calls if c[0] != "GET"]
    assert writes == [("PATCH", "/repos/ASM-21/SYNTHETIC-repo/issues/3",
                       {"title": "Schema check failed",
                        "body": "New details.\n\n<!-- failure-key:schema:demo -->\n"})]


def test_apply_reopen_sets_state_open():
    api = FakeAPI([ISSUES])
    gh_issue.apply(api, "fetch:upstream", "Upstream fetch failed", "Again.", [])
    method, path, payload = api.calls[-1]
    assert (method, path, payload["state"]) == (
        "PATCH", "/repos/ASM-21/SYNTHETIC-repo/issues/5", "open")


def test_apply_create_with_label():
    api = FakeAPI([ISSUES])
    msg = gh_issue.apply(api, "claims:readme", "Claims drifted", "Details.", ["pipeline-failure"])
    assert msg.startswith("created issue #99")
    assert api.calls[-1][0] == "POST"
    assert api.calls[-1][2]["labels"] == ["pipeline-failure"]


def test_apply_noop_makes_no_write():
    api = FakeAPI([ISSUES])
    gh_issue.apply(api, "schema:demo", "Schema check failed",
                   "Validation failed on an earlier run.", [])
    assert all(c[0] == "GET" for c in api.calls)


def test_pagination_finds_marker_on_second_page():
    filler = [{"number": n, "title": "x", "state": "open", "body": ""} for n in range(100, 200)]
    api = FakeAPI([filler, ISSUES])
    gh_issue.apply(api, "schema:demo", "Schema check failed", "New.", [])
    gets = [c for c in api.calls if c[0] == "GET"]
    assert len(gets) == 2
    assert api.calls[-1][1].endswith("/issues/3")


def test_dry_run_touches_no_network(monkeypatch, capsys):
    def boom(*a, **k):
        raise AssertionError("network used in dry run")

    monkeypatch.setattr(gh_issue.urllib.request, "urlopen", boom)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    code = gh_issue.main(["--dry-run", "--key", "schema:demo", "--title", "T", "--body", "B",
                          "--repo", "ASM-21/SYNTHETIC-repo",
                          "--issues-json", str(FIXTURES / "SYNTHETIC_issues.json")])
    assert code == 0
    out = capsys.readouterr().out
    assert "would update issue #3" in out
    assert "<!-- failure-key:schema:demo -->" in out


def test_missing_token_is_usage_error(monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    code = gh_issue.main(["--key", "k", "--title", "T", "--body", "B", "--repo", "a/b"])
    assert code == 2
    assert "GITHUB_TOKEN" in capsys.readouterr().err
