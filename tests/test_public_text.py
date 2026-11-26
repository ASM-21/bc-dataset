"""No tracked file names the build sandbox's own paths or session links (audit 5, A5-m3).

The repo is public. Paths of the machine an audit or build ran on, and links to the sessions
that ran it, mean nothing to a reader and are not part of the dataset. Audits write such paths
as `<scratch>/...`. The strings are built at run time so that this file does not hold them.
"""

from __future__ import annotations

import subprocess

import pytest

from tests.conftest import ROOT

FORBIDDEN = ("/home/" + "claude", "/root/" + ".ccr", "claude.ai/code/" + "session")


def _tracked() -> list[str]:
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True,
                             check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    return [p for p in out.decode("utf-8").split("\0") if p]


def test_no_sandbox_paths_or_session_links():
    found = []
    for rel in _tracked():
        path = ROOT / rel
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # binary (the social preview)
        for n, line in enumerate(text.splitlines(), start=1):
            found += [f"{rel}:{n}: {s}" for s in FORBIDDEN if s in line]
    assert found == []
