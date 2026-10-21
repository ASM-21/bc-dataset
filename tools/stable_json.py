"""Canonical JSON writer so unchanged outputs stay byte-identical.

Rules: keys sorted, two-space indent, separators "," and ": ", UTF-8 without
ASCII escaping, LF line endings, exactly one trailing newline. Floats use
Python's shortest round-trip form (repr), -0.0 becomes 0.0, and NaN or
Infinity are refused. Pass ndigits to round every float first. JSON Lines use
the same rules with compact separators, one object per line.

Examples:
  python tools/stable_json.py --check out/data.json
  python tools/stable_json.py --write out/data.json out/more.json

Exit codes: 0 ok, 1 a file is not canonical (with --check), 2 usage or read error.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
from collections.abc import Iterable
from pathlib import Path
from typing import Any


def _normalize(value: Any, ndigits: int | None, where: str = "$") -> Any:
    if isinstance(value, bool) or value is None or isinstance(value, (int, str)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{where}: NaN and Infinity are not allowed in JSON output")
        if ndigits is not None:
            value = round(value, ndigits)
        if value == 0.0:
            value = 0.0  # drops the sign of -0.0
        return value
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(f"{where}: object keys must be strings, got {type(key).__name__}")
            out[key] = _normalize(item, ndigits, f"{where}.{key}")
        return out
    if isinstance(value, (list, tuple)):
        return [_normalize(item, ndigits, f"{where}[{i}]") for i, item in enumerate(value)]
    raise TypeError(f"{where}: cannot write {type(value).__name__} as JSON")


def dumps(obj: Any, *, ndigits: int | None = None) -> str:
    """Return the canonical pretty JSON text for obj, ending in one newline."""
    text = json.dumps(
        _normalize(obj, ndigits),
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
        indent=2,
        separators=(",", ": "),
    )
    return text + "\n"


def dumps_line(obj: Any, *, ndigits: int | None = None) -> str:
    """Return one canonical compact JSON line (for JSONL), ending in a newline."""
    text = json.dumps(
        _normalize(obj, ndigits),
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    )
    return text + "\n"


def dumps_jsonl(rows: Iterable[Any], *, ndigits: int | None = None) -> str:
    return "".join(dumps_line(row, ndigits=ndigits) for row in rows)


def write_text_if_changed(path: str | os.PathLike[str], text: str) -> bool:
    """Write text as UTF-8 only if the bytes differ. Returns True if the file changed.

    The write is atomic: a temporary file in the same folder is renamed over
    the target, so a crash never leaves a half-written output.
    """
    target = Path(path)
    data = text.encode("utf-8")
    if target.exists() and target.read_bytes() == data:
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp_name, target)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return True


def write_if_changed(path: str | os.PathLike[str], obj: Any, *, ndigits: int | None = None) -> bool:
    """Write obj as canonical JSON only if the result differs from the file on disk."""
    return write_text_if_changed(path, dumps(obj, ndigits=ndigits))


def write_jsonl_if_changed(
    path: str | os.PathLike[str], rows: Iterable[Any], *, ndigits: int | None = None
) -> bool:
    return write_text_if_changed(path, dumps_jsonl(rows, ndigits=ndigits))


def canonical_text(path: Path) -> str:
    """Return the canonical form of an existing .json or .jsonl file."""
    raw = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl":
        rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
        return dumps_jsonl(rows)
    return dumps(json.loads(raw))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check or rewrite JSON and JSONL files in canonical form.",
        epilog=(
            "examples:\n"
            "  python tools/stable_json.py --check out/data.json\n"
            "  python tools/stable_json.py --write out/data.json out/rows.jsonl\n"
            "exit codes: 0 ok, 1 not canonical (--check), 2 usage or read error"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="fail if any file is not canonical")
    mode.add_argument("--write", action="store_true", help="rewrite files in canonical form")
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args(argv)

    bad: list[Path] = []
    changed = 0
    for path in args.files:
        try:
            expected = canonical_text(path)
        except (OSError, ValueError, TypeError) as exc:
            print(f"error: cannot read {path}: {exc}", file=sys.stderr)
            print("what to do: fix the file so it is valid JSON, then rerun.", file=sys.stderr)
            return 2
        if args.write:
            changed += write_text_if_changed(path, expected)
        elif path.read_text(encoding="utf-8") != expected:
            bad.append(path)

    if args.write:
        print(f"ok: rewrote {changed} of {len(args.files)} file(s)")
        return 0
    if bad:
        for path in bad:
            print(f"not canonical: {path}", file=sys.stderr)
        print("what to do: run with --write instead of --check.", file=sys.stderr)
        return 1
    print(f"ok: {len(args.files)} file(s) already canonical")
    return 0


if __name__ == "__main__":
    sys.exit(main())
