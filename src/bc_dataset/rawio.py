"""Read the decrypted text files of one BCData version folder.

Formats were learned from Battle Cats Ultimate and the nyanko crate (see
registry/columns.yml for the cited lines). Nothing here copies their code.

- DataLocal CSV files: comma separated, an optional "// comment" tail on a line,
  no header, except t_unit.csv which has 2 header lines.
- A cell past the end of a row, or an empty cell, reads as 0. Both BCU (array
  defaults inside a try block) and nyanko (column default "0") do this.
- Unit_Explanation<N>_<lang>.csv: "|" separated in en, kr and tw, "," in jp.
- Enemyname.tsv: one whole name per line, no separator.
"""

from __future__ import annotations

import re
from pathlib import Path

FOLDER_RE = re.compile(r"^(?P<version>\d+(?:\.\d+)+)(?P<region>en|jp|kr|tw)$")
UNIT_FILE_RE = re.compile(r"^unit(?P<num>\d{3,})\.csv$")
REGION_LANG = {"en": "en", "jp": "ja", "kr": "ko", "tw": "tw"}
# Invisible variation selectors that nyanko strips from names.
_SELECTORS = re.compile("[︀-️\U000e0100-\U000e01ef]")
_GARBAGE_ID = re.compile(r"^[0-9_-]+$")
PLACEHOLDER_NAMES = {"ダミー"}


class RawFormatError(Exception):
    """A raw file does not have the shape this builder expects."""


def read_text(path: Path) -> str:
    data = path.read_bytes()
    text = data.decode("utf-8-sig")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def data_rows(path: Path, header_lines: int = 0) -> list[list[str]]:
    """Rows of a DataLocal CSV, comments removed, header lines skipped.

    Blank lines after the last data row are ignored. A blank line between
    data rows would shift every later ID, so it is an error.
    """
    lines = read_text(path).split("\n")[header_lines:]
    rows: list[list[str]] = []
    blank_seen = False
    for number, line in enumerate(lines, start=header_lines + 1):
        body = line.split("//", 1)[0].strip()
        if not body:
            blank_seen = True
            continue
        if blank_seen:
            raise RawFormatError(f"{path.name}: blank line before data line {number}")
        rows.append([cell.strip() for cell in body.split(",")])
    return rows


def cell(row: list[str], index: int) -> int:
    """Integer at index; 0 when the row is shorter or the cell is empty."""
    if index >= len(row) or row[index] == "":
        return 0
    try:
        return int(row[index])
    except ValueError as exc:
        raise RawFormatError(f"cell {index} is not an integer: {row[index]!r}") from exc


def trunc_div4(value: int) -> int:
    """Integer division by 4 rounding toward zero, as Java and Rust do."""
    return -((-value) // 4) if value < 0 else value // 4


def clean_name(text: str) -> str | None:
    """A display name, or None for empty, placeholder or digit-only text."""
    name = _SELECTORS.sub("", text).strip().strip("　").strip()
    if not name or name in PLACEHOLDER_NAMES or _GARBAGE_ID.match(name):
        return None
    return name


def explanation_rows(path: Path) -> list[list[str]]:
    """Rows of Unit_Explanation<N>_<lang>.csv split on the file's separator."""
    text = read_text(path)
    sep = "|" if "|" in text else ","
    return [line.split(sep) for line in text.split("\n") if line.strip()]


def form_names(path: Path) -> list[str | None]:
    """Name per form row, with non-names dropped.

    A name is dropped when it is empty, digit-only or a placeholder, when it
    equals the previous form's name, or when it equals the first description
    field of the previous row (a shifted description, not a name).

    The repeated-name rule is stricter than nyanko's: nyanko drops a repeated
    name only when the descriptions also match, while this rule drops it
    whenever it equals the previous form's name (Andrew, 2026-10-23, D-31).
    """
    if not path.is_file():
        return []
    rows = explanation_rows(path)[:4]
    names: list[str | None] = []
    for i, parts in enumerate(rows):
        name = clean_name(parts[0]) if parts else None
        if name is not None and i > 0:
            prev = rows[i - 1]
            prev_desc = clean_name(prev[1]) if len(prev) > 1 else None
            if name == names[i - 1] or (prev_desc is not None and name == prev_desc):
                name = None
        names.append(name)
    return names


def enemy_names(path: Path) -> list[str | None]:
    if not path.is_file():
        return []
    lines = read_text(path).split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    return [clean_name(line) for line in lines]


def unit_files(data_local: Path) -> dict[int, Path]:
    """unit_id -> path of unitNNN.csv (unit_id = NNN - 1)."""
    found: dict[int, Path] = {}
    for path in data_local.iterdir():
        match = UNIT_FILE_RE.match(path.name)
        if match:
            found[int(match.group("num")) - 1] = path
    return dict(sorted(found.items()))


def parse_folder_name(name: str) -> tuple[str, str] | None:
    """('14.7.0', 'en') for '14.7.0en', else None."""
    match = FOLDER_RE.match(name)
    if not match:
        return None
    return match.group("version"), match.group("region")


def version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))
