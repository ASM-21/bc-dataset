"""Keep scheduled workflows alive with at most one small commit per quiet spell.

GitHub disables scheduled workflows in a public repo after a period with no
repository activity (see docs/MAINTAINING.md for the rule, its source and the
date it was checked). The keepalive workflow runs this script weekly:

  - newest commit on the checked-out branch older than 45 days
        -> rewrite .github/keepalive.txt with today's date and commit it
  - otherwise
        -> do nothing

The script commits but does not push; the workflow pushes. With 45 days and a
weekly run, the commit lands between day 45 and day 52, inside the limit.
Never change this to a daily commit (CLAUDE.md section 2).

Examples:
  python tools/keepalive.py --dry-run
  python tools/keepalive.py --now 2026-12-31T00:00:00Z --dry-run

Exit codes: 0 done (commit made or not needed), 2 git error.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THRESHOLD_DAYS = 45
KEEPALIVE_FILE = Path(".github/keepalive.txt")
COMMIT_MESSAGE = "Keep scheduled workflows active (no content change)"


def parse_time(text: str) -> datetime:
    value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise ValueError(f"{text!r} has no timezone; use a Z or +00:00 suffix")
    return value.astimezone(UTC)


def needs_keepalive(last_commit: datetime, now: datetime,
                    threshold_days: int = THRESHOLD_DAYS) -> bool:
    """True when the newest commit is strictly older than threshold_days."""
    return now - last_commit > timedelta(days=threshold_days)


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True,
                            check=False)
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def last_commit_time(root: Path, ref: str = "HEAD") -> datetime:
    return parse_time(git(root, "log", "-1", "--format=%cI", ref))


def file_text(now: datetime) -> str:
    return (
        f"Last keepalive commit: {now.strftime('%Y-%m-%d')}\n"
        "This file is rewritten only when the repo has had no commits for 45 days, so that\n"
        "GitHub keeps the scheduled workflows enabled. See docs/MAINTAINING.md.\n"
    )


def set_output(name: str, value: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(f"{name}={value}\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Commit a one-line change if the newest commit is older than 45 days.",
        epilog=(
            "examples:\n"
            "  python tools/keepalive.py --dry-run\n"
            "  python tools/keepalive.py --now 2026-12-31T00:00:00Z --dry-run\n"
            "exit codes: 0 done, 2 git error"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--now", type=parse_time, default=None,
                        help="pretend the current time is this ISO 8601 UTC time")
    parser.add_argument("--threshold-days", type=int, default=THRESHOLD_DAYS)
    parser.add_argument("--dry-run", action="store_true", help="decide, change nothing")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    now = args.now or datetime.now(UTC)
    root = args.root.resolve()
    try:
        last = last_commit_time(root)
        age_days = (now - last).total_seconds() / 86400
        if not needs_keepalive(last, now, args.threshold_days):
            print(f"keepalive: not needed (newest commit is {age_days:.1f} days old, "
                  f"threshold {args.threshold_days})")
            set_output("committed", "false")
            return 0
        if args.dry_run:
            print(f"keepalive: would commit {KEEPALIVE_FILE} (newest commit is "
                  f"{age_days:.1f} days old, threshold {args.threshold_days})")
            set_output("committed", "false")
            return 0
        target = root / KEEPALIVE_FILE
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(file_text(now), encoding="utf-8")
        git(root, "add", KEEPALIVE_FILE.as_posix())
        git(root, "commit", "-m", COMMIT_MESSAGE, "--", KEEPALIVE_FILE.as_posix())
        print(f"keepalive: committed {KEEPALIVE_FILE} (newest commit was {age_days:.1f} days "
              "old)")
        set_output("committed", "true")
        return 0
    except (RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        print("what to do: run inside a git checkout with at least one commit and a git "
              "identity set.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
