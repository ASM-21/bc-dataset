"""Read the decrypted text files of one BCData version folder.

Formats were learned from Battle Cats Ultimate and the nyanko crate (see
registry/columns.yml for the cited lines). Nothing here copies their code.

- DataLocal CSV files: comma separated, an optional "// comment" tail on a line,
  no header, except t_unit.csv which has 2 header lines.
- A cell past the end of a row, or an empty cell, reads as 0. Both BCU (array
  defaults inside a try block) and nyanko (column default "0") do this.
- Unit_Explanation<N>_<lang>.csv: "|" separated in en, kr and tw, "," in jp.
- Enemyname.tsv: one whole name per line, no separator.
- stage<family><map>_<stage>.csv (map-based stage families): line 1 is the
  castle line, line 2 the stage line, then one spawn line per enemy until a
  line that is empty of digits or starts with "0," (BCU Stage.java reads them
  this way). Comments after "//" are dropped.
- StageName_<family>_<lang>.csv: row m names the stages of map m, one field
  per stage, separated like Unit_Explanation files; "＠" marks the end. Fields
  after it are ignored; more end markers than lines stops the build (D-77).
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


# The stage number has at least 2 digits: the L family also has stageL000_100.csv to _112.csv
# (Stage 3 audit 2, finding A2-M1). BCU parses the number after the underscore as an integer.
STAGE_FILE_RE = re.compile(r"^stage(?P<family>[A-Z]+)(?P<map>\d{3})_(?P<stage>\d{2,})\.csv$")
# Any file that starts like a stage file of a published family (stage<family><digit>).
_STAGE_PREFIX_RE = re.compile(r"^stage(?P<family>[A-Z]+)\d")
# Map-based stage families published in stages and stage_spawns (docs/ID_SCHEME.md).
# Each one was matched family by family with battlecatsinfo's stage tables. Left out:
# the main chapters (stageNN, stageW, stageSpace, stageZ, stageNormal files, which
# use other layouts) and DM, which battlecatsinfo does not publish and BCU skips.
STAGE_FAMILIES = ("EX", "G", "L", "RA", "RB", "RC", "RCA", "RH", "RM", "RN", "RNA", "RND",
                  "RQ", "RR", "RS", "RSR", "RT", "RV")
STAGE_NAME_FILE = {"EX": "RE"}
STAGE_NAME_END = "＠"

# Every raw file the build reads, as (subfolder, file name pattern) in gitignore glob syntax;
# {lang} is the region's main language (REGION_LANG). `bc-dataset fetch --source forgejo`
# checks out only these, and `bc-dataset survey` describes exactly these. Keep it in step
# with build.py: a file the build reads but that is missing here is simply not fetched, and
# the build stops on the missing file.
PARSER_FILES = (
    ("DataLocal", "unit[0-9][0-9][0-9]*.csv"),
    ("DataLocal", "unitbuy.csv"),
    ("DataLocal", "unitlevel.csv"),
    ("DataLocal", "nyankoPictureBookData.csv"),
    ("DataLocal", "t_unit.csv"),
    ("DataLocal", "stage*.csv"),
    ("DataLocal", "Map_option.csv"),
    ("DataLocal", "Stage_option.csv"),
    ("DataLocal", "Charagroup.csv"),
    ("resLocal", "Unit_Explanation*_{lang}.csv"),
    ("resLocal", "Enemyname.tsv"),
    ("resLocal", "StageName_*_{lang}.csv"),
)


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


def stage_files(data_local: Path) -> dict[tuple[str, int, int], Path]:
    """(family, map, stage) -> path, for the published stage families.

    A file of a published family whose name does not fit the pattern is an error, so that a
    new naming scheme fails the build instead of silently dropping stages.
    """
    found = {}
    for path in data_local.iterdir():
        match = STAGE_FILE_RE.match(path.name)
        prefix = _STAGE_PREFIX_RE.match(path.name)
        if match is None and prefix and prefix.group("family") in STAGE_FAMILIES:
            raise RawFormatError(f"{path.name}: a stage file of family {prefix.group('family')} "
                                 "whose name is not stage<family><3-digit map>_<stage>.csv")
        if match and match.group("family") in STAGE_FAMILIES:
            key = (match.group("family"), int(match.group("map")), int(match.group("stage")))
            found[key] = path
    return dict(sorted(found.items()))


def stage_lines(path: Path) -> tuple[list[str], list[str], list[list[str]]]:
    """(castle line, stage line, spawn lines) of a map-based stage file, as cells."""
    lines = []
    for line in read_text(path).split("\n"):
        body = line.split("//", 1)[0].strip()
        if body:
            lines.append(body)
    if len(lines) < 2:
        raise RawFormatError(f"{path.name}: fewer than 2 lines (castle line and stage line)")

    def cells(body: str) -> list[str]:
        return [c.strip() for c in body.split(",")]

    spawns = []
    for body in lines[2:]:
        if not body[0].isdigit() or body.startswith("0,"):
            break
        spawns.append(cells(body))
    return cells(lines[0]), cells(lines[1]), spawns


# Raw files whose first line names their cells (D-63, D-69). The registry gives each column read
# from them a `raw_header`; Map_option.csv is read by those names, the other two by raw_index,
# and a build checks every name against the file it reads (build.header_cells).
HEADER_ROW_FILES = ("DataLocal/Map_option.csv", "DataLocal/Stage_option.csv",
                    "DataLocal/Charagroup.csv")


def header_names(path: Path) -> list[str]:
    """Cell names in the first line of a header-row file, in order.

    Stage_option.csv and Charagroup.csv start the line with "//" (a comment mark, not part of
    the first name); it is dropped.
    """
    if not path.is_file():
        raise RawFormatError(f"{path.name}: missing (needed for stage restrictions and stars)")
    first = read_text(path).split("\n", 1)[0].strip()
    return [name.strip() for name in first.removeprefix("//").split(",")]


def option_rows(path: Path) -> list[list[str]]:
    """Rows of Stage_option.csv, Map_option.csv or Charagroup.csv after their one header line.

    The header names the columns in Japanese (Stage_option.csv and Charagroup.csv start it with
    "//"). A missing file is an error: the stage restriction and star tables need all three.
    """
    if not path.is_file():
        raise RawFormatError(f"{path.name}: missing (needed for stage restrictions and stars)")
    return data_rows(path, header_lines=1)


# Map_option.csv header rows seen in BCData, oldest first (D-63). The build reads the star
# columns by these header names and refuses any other header, so a new layout stops the build
# until someone has read it. Seen (survey of 2026-11-11, Forgejo 8644713): 17 cells in 14.7.0
# to 15.0.3 (the GitHub copy's layout); 18 cells in 15.1.0 to 15.2.x (裏星解放 inserted at cell
# 2, the second XP2倍広告 renamed 生産額倍率); 19 cells in 15.3.0 to 15.5.x (統率力フラグ); 20
# cells in 15.6.0 on (ステージ全表示設定). BCU at 8920447e reads the newer layout: the star
# count from cell 1 and the stars from cell 3 (MapColc.java lines 110 and 113), cell 2 as a flag
# (line 118); at c84cc611 it read the stars from cell 2 (the older layout).
# 21 cells in jp 16.0.0 to 16.0.3 (survey of 2026-11-30, run 46514426956, Forgejo 2e46e56;
# en, kr and tw 15.7.1 keep the 20-cell layout): 上限拡張指定 inserted before マップ名, so the
# cells the dataset reads (stageID, 星解放, 星1倍率 to 星4倍率) do not move. What 上限拡張指定
# holds is UNKNOWN (OQ-35); it is not read and not published (D-77).
MAP_OPTION_HEADERS = (
    "stageID,星解放,星1倍率,星2倍率,星3倍率,星4倍率,ゲリラset,報酬リセットType,1度きり表示,表示順,"
    "インターバル,挑戦フラグ,マップ難易度,クリア後非表示,XP2倍広告,XP2倍広告,マップ名",
    "stageID,星解放,裏星解放,星1倍率,星2倍率,星3倍率,星4倍率,ゲリラset,報酬リセットType,1度きり表示,"
    "表示順,インターバル,挑戦フラグ,マップ難易度,クリア後非表示,XP2倍広告,生産額倍率,マップ名",
    "stageID,星解放,裏星解放,星1倍率,星2倍率,星3倍率,星4倍率,ゲリラset,報酬リセットType,1度きり表示,"
    "表示順,インターバル,挑戦フラグ,マップ難易度,クリア後非表示,XP2倍広告,生産額倍率,統率力フラグ,マップ名",
    "stageID,星解放,裏星解放,星1倍率,星2倍率,星3倍率,星4倍率,ゲリラset,報酬リセットType,1度きり表示,"
    "表示順,インターバル,挑戦フラグ,マップ難易度,クリア後非表示,XP2倍広告,生産額倍率,統率力フラグ,"
    "ステージ全表示設定,マップ名",
    "stageID,星解放,裏星解放,星1倍率,星2倍率,星3倍率,星4倍率,ゲリラset,報酬リセットType,1度きり表示,"
    "表示順,インターバル,挑戦フラグ,マップ難易度,クリア後非表示,XP2倍広告,生産額倍率,統率力フラグ,"
    "ステージ全表示設定,上限拡張指定,マップ名",
)
# Header names of the cells the dataset reads from Map_option.csv.
MAP_OPTION_NAMES = {"map_number": "stageID", "star_count": "星解放",
                    "star_1": "星1倍率", "star_2": "星2倍率", "star_3": "星3倍率",
                    "star_4": "星4倍率"}


def map_option(path: Path) -> tuple[dict[str, int], list[list[str]]]:
    """(cell index by MAP_OPTION_NAMES key, rows) of Map_option.csv, laid out by its header.

    The header must be one of MAP_OPTION_HEADERS, and every row must have as many cells as the
    header names; otherwise the file is refused (fail closed, D-63).
    """
    if not path.is_file():
        raise RawFormatError(f"{path.name}: missing (needed for stage restrictions and stars)")
    first = read_text(path).split("\n", 1)[0].strip()
    if first not in MAP_OPTION_HEADERS:
        raise RawFormatError(
            f"{path.name}: header row {first[:80]!r}... is not a known layout; read the new "
            "layout and add it to rawio.MAP_OPTION_HEADERS with its source (docs/MAINTAINING.md)")
    names = first.split(",")
    index = {key: names.index(name) for key, name in MAP_OPTION_NAMES.items()}
    rows = data_rows(path, header_lines=1)
    for row in rows:
        if len(row) != len(names):
            raise RawFormatError(f"{path.name}: line for map number {row[0]} has {len(row)} "
                                 f"cells, but its header names {len(names)}")
    return index, rows


def group_members(row: list[str], first: int) -> list[int]:
    """Unit IDs from cell `first` onward; empty cells (a trailing comma) are skipped."""
    out = []
    for index in range(first, len(row)):
        if row[index] != "":
            out.append(cell(row, index))
    return out


def stage_names(path: Path) -> dict[tuple[int, int], str]:
    """(map, stage) -> name from StageName_<family>_<lang>.csv; missing file gives {}.

    Names are read by position up to each line's end marker; how many fields a line has after
    that does not matter (trailing empty fields come and go between versions, D-77). A file with
    more end markers than non-blank lines has a line that holds two maps or a new column, a
    layout never seen in any surveyed folder (62 folders at Forgejo 8644713 and 2e46e56), so it
    is refused rather than read by position (fail closed, D-77).
    """
    if not path.is_file():
        return {}
    text = read_text(path)
    sep = "|" if "|" in text else ","
    lines = text.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    markers = sum(1 for line in lines for part in line.split(sep)
                  if part.strip() == STAGE_NAME_END)
    rows = sum(1 for line in lines if line.strip())
    if markers > rows:
        raise RawFormatError(
            f"{path.name}: {markers} end markers ({STAGE_NAME_END}) in {rows} lines; a line with "
            "more than one map is a layout not seen before, so read the new layout and record it "
            "with its source (docs/MAINTAINING.md)")
    out = {}
    # Every line is kept, even an empty one, so that line m stays map m.
    for map_index, parts in enumerate(line.split(sep) for line in lines):
        for stage_index, part in enumerate(parts):
            if part.strip() == STAGE_NAME_END:
                break
            name = clean_name(part)
            if name is not None:
                out[(map_index, stage_index)] = name
    return out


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
