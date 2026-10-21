"""Keep numbers in the docs equal to numbers produced from real outputs.

A claim marker in README.md or docs/**/*.md looks like

    <!-- claim:some-id -->42<!-- /claim -->

and the text between the markers must equal what a producer returns.
Producers live in claims/*.py; each module exposes
CLAIMS: dict[str, Callable[[], str]]. Files whose name starts with "_" are
skipped, and docs/inputs/ (copies of sibling repos' docs) is never scanned.

Caveats: every ID listed in caveats.txt (one per line, "#" starts a comment)
must appear exactly once as <!-- caveat:ID --> in README.md or docs, so a
caveat paragraph cannot be deleted silently.

Modes:
  python tools/claims.py                 check (default): fail on any mismatch
  python tools/claims.py --write         rewrite the text inside each marker
  python tools/claims.py --lint-numbers  warn about numbers outside markers

Exit codes: 0 ok, 1 mismatch or caveat problem, 2 setup error (a producer
cannot be loaded, duplicate claim IDs, a malformed marker).
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CLAIM_RE = re.compile(
    r"<!-- claim:(?P<id>[A-Za-z0-9][A-Za-z0-9_.-]*) -->(?P<body>.*?)<!-- /claim -->", re.S
)
CLAIM_OPEN_RE = re.compile(r"<!-- claim:")
CAVEAT_RE = re.compile(r"<!-- caveat:(?P<id>[A-Za-z0-9][A-Za-z0-9_.-]*) -->")
FENCE_RE = re.compile(r"^(?P<fence>`{3,}|~{3,})(?P<info>.*)$")

# Files never linted for loose numbers: generated from schemas, not prose.
LINT_SKIP = {"docs/DATA_DICTIONARY.md"}


class SetupError(Exception):
    """A problem with the claim setup itself rather than a stale number."""


@dataclass
class Marker:
    path: Path
    line: int
    claim_id: str
    found: str


def doc_files(root: Path) -> list[Path]:
    files = []
    readme = root / "README.md"
    if readme.is_file():
        files.append(readme)
    docs = root / "docs"
    if docs.is_dir():
        for path in sorted(docs.rglob("*.md")):
            rel = path.relative_to(root).as_posix()
            if rel.startswith("docs/inputs/"):
                continue
            files.append(path)
    return files


def rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def load_producers(root: Path) -> dict[str, Callable[[], str]]:
    producers: dict[str, Callable[[], str]] = {}
    origin: dict[str, str] = {}
    claims_dir = root / "claims"
    if not claims_dir.is_dir():
        return producers
    added = str(root)
    sys.path.insert(0, added)
    try:
        for path in sorted(claims_dir.glob("*.py")):
            if path.name.startswith("_"):
                continue
            spec = importlib.util.spec_from_file_location(f"_claims_{path.stem}", path)
            if spec is None or spec.loader is None:
                raise SetupError(f"{rel(path, root)}: cannot be imported")
            module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
            except Exception as exc:  # report any import failure plainly
                raise SetupError(f"{rel(path, root)}: import failed: {exc!r}") from exc
            table = getattr(module, "CLAIMS", None)
            if not isinstance(table, dict):
                raise SetupError(f"{rel(path, root)}: has no CLAIMS dict")
            for claim_id, func in table.items():
                if not callable(func):
                    raise SetupError(f"{rel(path, root)}: CLAIMS[{claim_id!r}] is not callable")
                if claim_id in producers:
                    raise SetupError(
                        f"claim ID {claim_id!r} is defined twice: "
                        f"{origin[claim_id]} and {rel(path, root)}"
                    )
                producers[claim_id] = func
                origin[claim_id] = rel(path, root)
    finally:
        sys.path.remove(added)
    return producers


_INLINE_CODE_RE = re.compile(r"(`+)(?!`).+?(?<!`)\1(?!`)")


def code_masked(text: str) -> str:
    """Blank out fenced code blocks and inline code, keeping offsets and newlines.

    Markers shown as examples inside code are documentation, not markers.
    """
    lines = text.split("\n")
    out = []
    fence: str | None = None
    for line in lines:
        m = FENCE_RE.match(line.lstrip())
        if fence is None and m:
            fence = m.group("fence")
            out.append(" " * len(line))
        elif fence is not None:
            if line.strip().startswith(fence) and line.strip().strip(fence[0]) == "":
                fence = None
            out.append(" " * len(line))
        else:
            out.append(_INLINE_CODE_RE.sub(lambda x: " " * len(x.group(0)), line))
    return "\n".join(out)


def find_markers(path: Path, text: str, root: Path) -> list[Marker]:
    masked = code_masked(text)
    markers = [
        Marker(path, text.count("\n", 0, m.start()) + 1, m.group("id"),
               text[m.start("body"):m.end("body")])
        for m in CLAIM_RE.finditer(masked)
    ]
    opens = len(CLAIM_OPEN_RE.findall(masked))
    if opens != len(markers):
        raise SetupError(
            f"{rel(path, root)}: {opens} claim opening marker(s) but {len(markers)} complete "
            "pair(s); every <!-- claim:ID --> needs a matching <!-- /claim -->"
        )
    return markers


def produce(claim_id: str, producers: dict[str, Callable[[], str]]) -> str:
    try:
        value = producers[claim_id]()
    except Exception as exc:
        raise SetupError(f"producer for {claim_id!r} raised {exc!r}") from exc
    if not isinstance(value, str):
        raise SetupError(f"producer for {claim_id!r} returned {type(value).__name__}, not str")
    return value


def read_caveat_ids(root: Path) -> list[str]:
    path = root / "caveats.txt"
    if not path.is_file():
        return []
    ids = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            ids.append(line)
    return ids


def check_caveats(root: Path, texts: dict[Path, str]) -> list[str]:
    problems = []
    required = read_caveat_ids(root)
    seen: dict[str, list[str]] = {}
    for path, text in texts.items():
        for m in CAVEAT_RE.finditer(code_masked(text)):
            line = text.count("\n", 0, m.start()) + 1
            seen.setdefault(m.group("id"), []).append(f"{rel(path, root)}:{line}")
    for caveat_id in required:
        places = seen.get(caveat_id, [])
        if not places:
            problems.append(
                f"caveat {caveat_id!r} is listed in caveats.txt but its "
                f"<!-- caveat:{caveat_id} --> marker is missing from README.md and docs/"
            )
        elif len(places) > 1:
            problems.append(
                f"caveat {caveat_id!r} appears {len(places)} times ({', '.join(places)}); "
                "it must appear exactly once"
            )
    for caveat_id, places in sorted(seen.items()):
        if caveat_id not in required:
            print(
                f"warning: caveat {caveat_id!r} at {places[0]} is not listed in caveats.txt, "
                "so deleting it would not be caught",
                file=sys.stderr,
            )
    return problems


def run_check(root: Path, write: bool) -> int:
    files = doc_files(root)
    texts = {path: path.read_text(encoding="utf-8") for path in files}
    producers = load_producers(root)
    markers: list[Marker] = []
    for path, text in texts.items():
        markers.extend(find_markers(path, text, root))

    problems: list[str] = []
    unknown = [m for m in markers if m.claim_id not in producers]
    for m in unknown:
        problems.append(
            f"{rel(m.path, root)}:{m.line}: claim {m.claim_id!r} has no producer in claims/*.py"
        )

    expected = {cid: produce(cid, producers) for cid in sorted({m.claim_id for m in markers})
                if cid in producers}

    if write:
        changed = 0
        for path, text in texts.items():
            pieces = []
            last = 0
            for m in CLAIM_RE.finditer(code_masked(text)):
                cid = m.group("id")
                if cid in expected:
                    pieces.append(text[last:m.start("body")])
                    pieces.append(expected[cid])
                    last = m.end("body")
            pieces.append(text[last:])
            new_text = "".join(pieces)
            if new_text != text:
                path.write_text(new_text, encoding="utf-8")
                texts[path] = new_text
                changed += 1
        print(f"claims: rewrote markers in {changed} file(s)")
    else:
        for m in markers:
            if m.claim_id in expected and m.found != expected[m.claim_id]:
                problems.append(
                    f"{rel(m.path, root)}:{m.line}: claim {m.claim_id!r} is stale\n"
                    f"    expected: {expected[m.claim_id]!r}\n"
                    f"    found:    {m.found!r}"
                )

    for cid in sorted(set(producers) - {m.claim_id for m in markers}):
        print(f"warning: producer {cid!r} is not used by any marker", file=sys.stderr)

    problems.extend(check_caveats(root, texts))

    if not markers:
        print("note: no claim markers found in README.md or docs/; nothing to check")
    if problems:
        for problem in problems:
            print(f"FAIL {problem}", file=sys.stderr)
        print(
            f"claims: {len(problems)} problem(s). What to do: run `make claims` to rewrite "
            "stale numbers, add a producer for unknown IDs, or restore deleted caveats.",
            file=sys.stderr,
        )
        return 1
    caveats = len(read_caveat_ids(root))
    print(f"claims: ok ({len(markers)} marker(s), {caveats} caveat(s))")
    return 0


# ---- number lint -----------------------------------------------------------

_MASK_PATTERNS = [
    CLAIM_RE,
    re.compile(r"<!--.*?-->", re.S),
    re.compile(r"https?://[^\s)>\]]+"),
    re.compile(r"\]\([^)]*\)"),
    # versions: 1.2.3, v15, v1.2, "version 15.6", "Python 3.12+", "Draft 2020-12"
    re.compile(r"\b\d+\.\d+\.\d+(?:\.\d+)*\b"),
    re.compile(r"\bv\d+(?:\.\d+)*\b"),
    re.compile(r"(?i)\b(?:version|python|node|draft|pillow|uv|ruff|pytest)\s+\d+(?:[.-]\d+)*\+?"),
    # section-style references
    re.compile(r"(?i)\b(?:section|sections|step|steps|stage|stages|part|milestone)\s+\d+"
               r"(?:\s*(?:,|and|or|to)\s*\d+)*"),
]
_HEADING_NUM_RE = re.compile(r"^(#{1,6}\s+)(\d+(?:\.\d+)*\.?)(?=\s)")
_LIST_NUM_RE = re.compile(r"^(\s*)(\d+[.)])(?=\s)")
_NUMBER_RE = re.compile(r"(?<![\w.])\d+(?:[.,:/-]\d+)*(?![\w])")
_YEAR_RE = re.compile(r"(?:19|20)\d\d")


def _mask(text: str, pattern: re.Pattern[str]) -> str:
    return pattern.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


def _mask_console_examples(text: str) -> str:
    lines = text.split("\n")
    out = []
    inside: str | None = None
    for line in lines:
        m = FENCE_RE.match(line)
        if inside is None and m and m.group("info").split()[:2] == ["console", "example"]:
            inside = m.group("fence")
            out.append(" " * len(line))
            continue
        if inside is not None:
            if line.strip() == inside:
                inside = None
            out.append(" " * len(line))
            continue
        out.append(line)
    return "\n".join(out)


def loose_numbers(text: str) -> list[tuple[int, str, str]]:
    """Return (line, number, line text) for numbers that sit outside claim markers."""
    masked = _mask_console_examples(text)
    for pattern in _MASK_PATTERNS:
        masked = _mask(masked, pattern)
    found = []
    original_lines = text.split("\n")
    for index, line in enumerate(masked.split("\n")):
        line = _HEADING_NUM_RE.sub(lambda m: m.group(1) + " " * len(m.group(2)), line)
        line = _LIST_NUM_RE.sub(lambda m: m.group(1) + " " * len(m.group(2)), line)
        for m in _NUMBER_RE.finditer(line):
            number = m.group(0)
            if _YEAR_RE.fullmatch(number):
                continue
            found.append((index + 1, number, original_lines[index].strip()))
    return found


def run_lint(root: Path) -> int:
    total = 0
    for path in doc_files(root):
        if rel(path, root) in LINT_SKIP:
            continue
        for line, number, context in loose_numbers(path.read_text(encoding="utf-8")):
            total += 1
            print(f"{rel(path, root)}:{line}: {number}: {context[:100]}")
    print(
        f"lint-numbers: {total} number(s) outside claim markers (warnings only). "
        "Numbers about the game or about outputs belong inside a claim marker."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check, rewrite or lint claim markers in README.md and docs/.",
        epilog=(
            "examples:\n"
            "  python tools/claims.py\n"
            "  python tools/claims.py --write\n"
            "  python tools/claims.py --lint-numbers\n"
            "exit codes: 0 ok, 1 stale claim or caveat problem, 2 setup error"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="rewrite marker contents")
    mode.add_argument("--lint-numbers", action="store_true", help="list numbers outside markers")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.lint_numbers:
            return run_lint(root)
        return run_check(root, write=args.write)
    except SetupError as exc:
        print(f"error: {exc}", file=sys.stderr)
        print("what to do: fix the claim setup named above, then rerun.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
