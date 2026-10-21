"""Open or update exactly one GitHub issue per failure key.

Pipelines fail closed (CLAUDE.md A7): they keep the last good output and
report the failure here. Each failure has a short stable key such as
"schema:events" or "fetch:upstream-403". The issue body carries a hidden
marker <!-- failure-key:KEY --> and this script finds the issue by that
marker, so the same failure never opens a second issue:

  - an open issue has the marker      -> update its title and body
  - only closed issues have it         -> reopen the newest one and update it
  - no issue has it                    -> create one (with --label, if given)

Uses the GitHub REST API with the GITHUB_TOKEN of the workflow (needs
"issues: write"). The repo comes from --repo or GITHUB_REPOSITORY.

Examples:
  python tools/gh_issue.py --dry-run --key schema:demo --title "Schema check failed" \\
      --body "Validation failed on the latest run."
  python tools/gh_issue.py --key fetch:upstream --title "Upstream fetch failed" \\
      --body-file report.md --label pipeline-failure

--dry-run prints what would happen and touches no network. Add
--issues-json FILE (a saved list of issues as the API returns them) to see the
exact action that would be taken.

Exit codes: 0 done, 1 the API call failed, 2 usage error (bad key, no token).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}$")
MARKER_RE = re.compile(r"\n*<!-- failure-key:[^>]*-->\n*")
PER_PAGE = 100
MAX_PAGES = 50


class UsageError(Exception):
    pass


class ApiError(Exception):
    pass


def marker(key: str) -> str:
    if not KEY_RE.match(key):
        raise UsageError(
            f"bad failure key {key!r}: use letters, digits and . _ : / - (at most 100 chars)"
        )
    return f"<!-- failure-key:{key} -->"


def build_body(key: str, body: str) -> str:
    """Return body with exactly one marker for key, at the end."""
    clean = MARKER_RE.sub("\n", body).strip()
    return f"{clean}\n\n{marker(key)}\n"


@dataclass
class Plan:
    action: str  # create, update, reopen or none
    title: str
    body: str
    number: int | None = None
    duplicates: list[int] = field(default_factory=list)


def plan(issues: list[dict[str, Any]], key: str, title: str, body: str) -> Plan:
    tag = marker(key)
    full_body = build_body(key, body)
    matches = [
        issue for issue in issues
        if "pull_request" not in issue and tag in (issue.get("body") or "")
    ]
    open_issues = sorted((i for i in matches if i.get("state") == "open"),
                         key=lambda i: i["number"])
    closed = sorted((i for i in matches if i.get("state") != "open"),
                    key=lambda i: i["number"], reverse=True)
    if open_issues:
        target = open_issues[0]
        dups = [i["number"] for i in open_issues[1:]]
        if target.get("body") == full_body and target.get("title") == title:
            return Plan("none", title, full_body, target["number"], dups)
        return Plan("update", title, full_body, target["number"], dups)
    if closed:
        return Plan("reopen", title, full_body, closed[0]["number"])
    return Plan("create", title, full_body)


class GitHubAPI:
    def __init__(self, repo: str, token: str, api_url: str = "https://api.github.com") -> None:
        if not re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", repo):
            raise UsageError(f"bad repo {repo!r}: expected OWNER/NAME")
        self.repo = repo
        self.token = token
        self.api_url = api_url.rstrip("/")

    def request(self, method: str, path: str, payload: dict | None = None) -> Any:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(  # noqa: S310 (fixed https API base)
            f"{self.api_url}{path}", data=data, method=method,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
                "User-Agent": f"gh_issue.py ({self.repo})",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310
                return json.loads(resp.read().decode("utf-8") or "null")
        except urllib.error.HTTPError as exc:
            raise ApiError(f"{method} {path}: HTTP {exc.code} {exc.reason}") from exc
        except urllib.error.URLError as exc:
            raise ApiError(f"{method} {path}: {exc.reason}") from exc

    def list_issues(self) -> list[dict[str, Any]]:
        issues: list[dict[str, Any]] = []
        for page in range(1, MAX_PAGES + 1):
            batch = self.request(
                "GET",
                f"/repos/{self.repo}/issues?state=all&per_page={PER_PAGE}&page={page}"
                "&sort=created&direction=asc",
            )
            if not isinstance(batch, list):
                raise ApiError("unexpected response when listing issues")
            issues.extend(batch)
            if len(batch) < PER_PAGE:
                break
        return issues

    def create(self, title: str, body: str, labels: list[str]) -> dict[str, Any]:
        payload: dict[str, Any] = {"title": title, "body": body}
        if labels:
            payload["labels"] = labels
        return self.request("POST", f"/repos/{self.repo}/issues", payload)

    def update(self, number: int, title: str, body: str, reopen: bool) -> dict[str, Any]:
        payload: dict[str, Any] = {"title": title, "body": body}
        if reopen:
            payload["state"] = "open"
        return self.request("PATCH", f"/repos/{self.repo}/issues/{number}", payload)


def apply(api: GitHubAPI, key: str, title: str, body: str, labels: list[str]) -> str:
    p = plan(api.list_issues(), key, title, body)
    for dup in p.duplicates:
        print(f"warning: issue #{dup} also carries key {key!r}; close it by hand",
              file=sys.stderr)
    if p.action == "create":
        created = api.create(p.title, p.body, labels)
        return f"created issue #{created.get('number')} for key {key!r}"
    if p.action == "none":
        return f"issue #{p.number} for key {key!r} is already up to date"
    if p.number is None:
        raise ApiError(f"internal error: plan {p.action!r} has no issue number")
    api.update(p.number, p.title, p.body, reopen=p.action == "reopen")
    verb = "reopened and updated" if p.action == "reopen" else "updated"
    return f"{verb} issue #{p.number} for key {key!r}"


def describe(p: Plan, key: str) -> str:
    if p.action == "create":
        return f"would create a new issue for key {key!r}"
    if p.action == "none":
        return f"would leave issue #{p.number} unchanged (already up to date)"
    if p.action == "reopen":
        return f"would reopen issue #{p.number} and update its title and body"
    return f"would update issue #{p.number}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Open or update exactly one GitHub issue per failure key.",
        epilog=(
            "examples:\n"
            '  python tools/gh_issue.py --dry-run --key schema:demo --title "Schema check '
            'failed" --body "Validation failed."\n'
            '  python tools/gh_issue.py --key fetch:upstream --title "Upstream fetch failed" '
            "--body-file report.md --label pipeline-failure\n"
            "exit codes: 0 done, 1 API call failed, 2 usage error"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--key", required=True, help="stable failure key")
    parser.add_argument("--title", required=True)
    body = parser.add_mutually_exclusive_group(required=True)
    body.add_argument("--body")
    body.add_argument("--body-file", type=Path)
    parser.add_argument("--label", action="append", default=[], help="label for new issues")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"))
    parser.add_argument("--dry-run", action="store_true", help="print the plan, no network")
    parser.add_argument("--issues-json", type=Path, help="with --dry-run: saved issue list")
    args = parser.parse_args(argv)

    try:
        text = args.body if args.body is not None else args.body_file.read_text("utf-8")
        tag = marker(args.key)
        if args.dry_run:
            print(f"dry run: no network calls. Marker: {tag}")
            if args.issues_json:
                issues = json.loads(args.issues_json.read_text("utf-8"))
                p = plan(issues, args.key, args.title, text)
                print(describe(p, args.key))
                for dup in p.duplicates:
                    print(f"warning: issue #{dup} also carries this key")
            else:
                print(f"would list issues in {args.repo or '(GITHUB_REPOSITORY not set)'}, "
                      "then update the one whose body has the marker, reopen it if closed, "
                      "or create a new one")
            print(f"title: {args.title}")
            print("body:")
            print(build_body(args.key, text), end="")
            return 0
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise UsageError("GITHUB_TOKEN is not set. In a workflow, pass "
                             "env: GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}")
        if not args.repo:
            raise UsageError("no repo: pass --repo OWNER/NAME or set GITHUB_REPOSITORY")
        api = GitHubAPI(args.repo, token, os.environ.get("GITHUB_API_URL",
                                                         "https://api.github.com"))
        print(apply(api, args.key, args.title, text, args.label))
        return 0
    except (UsageError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        print("what to do: fix the arguments or environment named above.", file=sys.stderr)
        return 2
    except ApiError as exc:
        print(f"error: GitHub API call failed: {exc}", file=sys.stderr)
        print("what to do: check that the workflow has 'issues: write' permission.",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
