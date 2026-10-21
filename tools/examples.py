"""Run every console example in README.md and docs/ so the docs cannot rot.

A console example is a fenced block whose info string starts with
"console example":

    ```console example
    $ python tools/stable_json.py --check some/file.json
    ok: 1 file(s) already canonical
    ```

Lines starting with "$ " are commands. They run through the shell from the
repo root, one at a time, with a timeout. The lines after a command, up to the
next command, are its expected output (stdout and stderr together). Trailing
spaces and trailing blank lines are ignored. A line that is exactly "..."
matches any number of lines, including none.

Every command must exit 0. Add exit=N to the info string ("console example
exit=2") when the last command of the block is expected to exit with N;
earlier commands in that block must still exit 0. Add timeout=SECONDS to
change the default timeout of 60 seconds.

Rule: example commands must not modify tracked files. In a git checkout this
script compares the working tree before and after and fails if a tracked file
changed. Write any scratch output to an ignored or temporary location.

Commands see the folder of the running Python first on PATH, so "python" in
an example means the same interpreter that runs this script.

Examples:
  python tools/examples.py
  python tools/examples.py docs/MAINTAINING.md

Exit codes: 0 all examples passed, 1 an example failed, 2 a malformed block.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TIMEOUT = 60.0
FENCE_RE = re.compile(r"^(?P<fence>`{3,}|~{3,})(?P<info>.*)$")


class MalformedExample(Exception):
    pass


@dataclass
class Step:
    command: str
    line: int
    expected: list[str] = field(default_factory=list)


@dataclass
class Example:
    path: Path
    line: int
    exit_code: int
    timeout: float
    steps: list[Step]


def doc_files(root: Path) -> list[Path]:
    files = [root / "README.md"] if (root / "README.md").is_file() else []
    if (root / "docs").is_dir():
        files += [
            p for p in sorted((root / "docs").rglob("*.md"))
            if not p.relative_to(root).as_posix().startswith("docs/inputs/")
        ]
    return files


def _clean(lines: list[str]) -> list[str]:
    out = [line.rstrip() for line in lines]
    while out and out[-1] == "":
        out.pop()
    return out


def parse_examples(path: Path, text: str) -> list[Example]:
    examples: list[Example] = []
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        m = FENCE_RE.match(lines[i])
        if not m:
            i += 1
            continue
        fence, info = m.group("fence"), m.group("info").split()
        start = i
        i += 1
        body: list[tuple[int, str]] = []
        while i < len(lines) and not (
            lines[i].strip().startswith(fence) and lines[i].strip().strip(fence[0]) == ""
        ):
            body.append((i + 1, lines[i]))
            i += 1
        i += 1  # skip closing fence
        if info[:2] != ["console", "example"]:
            continue
        exit_code, timeout = 0, DEFAULT_TIMEOUT
        for option in info[2:]:
            key, _, value = option.partition("=")
            try:
                if key == "exit":
                    exit_code = int(value)
                elif key == "timeout":
                    timeout = float(value)
                else:
                    raise ValueError(option)
            except ValueError as exc:
                raise MalformedExample(
                    f"{path}:{start + 1}: unknown or bad option {option!r} "
                    "(allowed: exit=N, timeout=SECONDS)"
                ) from exc
        steps: list[Step] = []
        for number, line in body:
            if line.startswith("$ "):
                steps.append(Step(line[2:].strip(), number))
            elif steps:
                steps[-1].expected.append(line)
            elif line.strip():
                raise MalformedExample(
                    f"{path}:{number}: output line before the first '$ ' command"
                )
        if not steps:
            raise MalformedExample(f"{path}:{start + 1}: console example has no '$ ' command")
        for step in steps:
            step.expected = _clean(step.expected)
        examples.append(Example(path, start + 1, exit_code, timeout, steps))
    return examples


def lines_match(expected: list[str], actual: list[str]) -> bool:
    """Match line lists where an expected line of exactly '...' matches any run of lines."""
    n, m = len(expected), len(actual)
    # ok[i][j]: expected[i:] matches actual[j:]
    ok = [[False] * (m + 1) for _ in range(n + 1)]
    ok[n][m] = True
    for i in range(n - 1, -1, -1):
        for j in range(m, -1, -1):
            if expected[i] == "...":
                ok[i][j] = ok[i + 1][j] or (j < m and ok[i][j + 1])
            else:
                ok[i][j] = j < m and expected[i] == actual[j] and ok[i + 1][j + 1]
    return ok[0][0]


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
    env.update({"NO_COLOR": "1", "TERM": "dumb", "COLUMNS": "100",
                "PYTHONIOENCODING": "utf-8", "PYTHONHASHSEED": "0"})
    return env


def run_step(step: Step, root: Path, timeout: float) -> tuple[int | None, list[str]]:
    try:
        proc = subprocess.run(
            step.command, shell=True, cwd=root, env=_env(), timeout=timeout,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace",
        )
    except subprocess.TimeoutExpired:
        return None, [f"(timed out after {timeout:g} seconds)"]
    return proc.returncode, _clean(proc.stdout.splitlines())


def _tree_fingerprint(root: Path) -> str | None:
    """Hash of tracked-file changes, or None outside a git work tree."""
    try:
        inside = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root,
                                capture_output=True, text=True, check=False)
        if inside.returncode != 0 or inside.stdout.strip() != "true":
            return None
        diff = subprocess.run(["git", "diff", "HEAD", "--binary"], cwd=root,
                              capture_output=True, check=False)
        if diff.returncode != 0:  # for example a repo with no commits yet
            diff = subprocess.run(["git", "diff", "--binary"], cwd=root,
                                  capture_output=True, check=False)
        status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                                cwd=root, capture_output=True, check=False)
    except FileNotFoundError:
        return None
    return hashlib.sha256(diff.stdout + b"\0" + status.stdout).hexdigest()


def run_examples(files: list[Path], root: Path) -> int:
    examples: list[Example] = []
    for path in files:
        examples.extend(parse_examples(path, path.read_text(encoding="utf-8")))
    if not examples:
        print("note: no console examples found; nothing to run")
        return 0

    before = _tree_fingerprint(root)
    failures = 0
    for ex in examples:
        where = ex.path.relative_to(root).as_posix() if ex.path.is_relative_to(root) else ex.path
        for index, step in enumerate(ex.steps):
            want_exit = ex.exit_code if index == len(ex.steps) - 1 else 0
            code, actual = run_step(step, root, ex.timeout)
            problems = []
            if code != want_exit:
                problems.append(f"exit code {code}, expected {want_exit}")
            if not lines_match(step.expected, actual):
                problems.append("output differs")
            if problems:
                failures += 1
                print(f"FAIL {where}:{step.line}: $ {step.command}", file=sys.stderr)
                print(f"    {'; '.join(problems)}", file=sys.stderr)
                diff = difflib.unified_diff(step.expected, actual, "expected", "actual",
                                            lineterm="")
                for line in diff:
                    print(f"    {line}", file=sys.stderr)
    after = _tree_fingerprint(root)
    if before is not None and before != after:
        failures += 1
        print("FAIL an example command modified tracked files (see `git status`). "
              "Example commands must not modify tracked files.", file=sys.stderr)

    total = sum(len(ex.steps) for ex in examples)
    if failures:
        print(f"examples: {failures} failure(s) in {total} command(s). What to do: fix the "
              "command or update the expected output in the doc.", file=sys.stderr)
        return 1
    print(f"examples: ok ({total} command(s) in {len(examples)} example block(s))")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run console examples from README.md and docs/ and compare output.",
        epilog=(
            "examples:\n"
            "  python tools/examples.py\n"
            "  python tools/examples.py docs/MAINTAINING.md\n"
            "exit codes: 0 passed, 1 an example failed, 2 a malformed example block"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("files", nargs="*", type=Path, help="Markdown files (default: all docs)")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    files = [(root / f).resolve() for f in args.files] if args.files else doc_files(root)
    try:
        return run_examples(files, root)
    except MalformedExample as exc:
        print(f"error: malformed console example at {exc}", file=sys.stderr)
        print("what to do: fix the block so it starts with a '$ ' command.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
