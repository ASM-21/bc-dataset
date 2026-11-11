"""Describe the shape of every raw file the parser reads, without its values.

`bc-dataset survey --input <fetched folder> --out survey.json` reads every
version folder in the fetch manifest (any number of versions per region) and
writes, per folder and per file (or per family of files such as unitNNN.csv),
structure facts only:

- how many files, lines and data rows; rows per file for file families
- the distribution of fields per row (split the way the parser splits)
- the header row, only for files whose first line is a header of column names
  (Map_option.csv, Stage_option.csv, Charagroup.csv); for t_unit.csv only the
  field counts of its 2 numeric header lines
- quirks: byte order mark, CRLF or mixed line ends, no final newline, text
  that is not UTF-8, blank lines inside the data, "//" comment tails, a
  trailing delimiter, cells that are not integers in numeric files, the
  delimiter of name files, the "＠" end marker of stage name files

No cell value, name or other text from a data row is written. The output is
deterministic: sorted keys, counts only, and the manifest's own fields.
This is what shows how newer versions changed before their files are read
(docs/LIVE_DATA.md).
"""

from __future__ import annotations

import fnmatch
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from . import fetch, rawio

SCHEMA_VERSION = "1.0.0"
# Files whose first line names the columns (rawio.option_rows skips it). Their header text is
# written to the survey; no other line of any file is.
HEADER_FILES = {"Map_option.csv": 1, "Stage_option.csv": 1, "Charagroup.csv": 1}
NUMERIC_HEADER_LINES = {"t_unit.csv": 2}
SINGLE_NUMERIC = ("unitbuy.csv", "unitlevel.csv", "nyankoPictureBookData.csv", "t_unit.csv",
                  "Map_option.csv", "Stage_option.csv", "Charagroup.csv")
_INT = re.compile(r"^-?\d+$")
_NUMBERED = re.compile(r"(\d+)")


def _hist(counter: Counter) -> dict[str, int]:
    """A histogram with string keys in numeric order (JSON object keys are strings)."""
    def key(item: tuple[Any, int]) -> tuple[int, Any]:
        k = item[0]
        return (0, k) if isinstance(k, int) else (1, str(k))
    return {str(k): v for k, v in sorted(counter.items(), key=key)}


class Stats:
    """Counts gathered over one file or a family of files."""

    def __init__(self) -> None:
        self.files = 0
        self.bytes = 0
        self.encoding: Counter = Counter()
        self.line_ends: Counter = Counter()
        self.no_final_newline = 0
        self.lines = 0
        self.data_rows = 0
        self.blank_inside = 0
        self.blank_trailing = 0
        self.comment_tail_rows = 0
        self.trailing_delimiter_rows = 0
        self.non_integer_rows = 0
        self.fields: Counter = Counter()
        self.rows_per_file: Counter = Counter()
        self.delimiters: Counter = Counter()
        self.header_fields: list[Counter] = []
        self.header_text: Counter = Counter()

    def text(self, path: Path) -> str | None:
        """Decode like rawio.read_text, recording encoding and line-end quirks."""
        data = path.read_bytes()
        self.files += 1
        self.bytes += len(data)
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            self.encoding["not_utf8"] += 1
            return None
        self.encoding["utf8_bom" if data.startswith(b"\xef\xbb\xbf") else "utf8"] += 1
        crlf = data.count(b"\r\n")
        lone_cr = data.count(b"\r") - crlf
        lone_lf = data.count(b"\n") - crlf
        kinds = [k for k, n in (("crlf", crlf), ("cr", lone_cr), ("lf", lone_lf)) if n]
        self.line_ends["mixed" if len(kinds) > 1 else (kinds[0] if kinds else "none")] += 1
        if data and not data.endswith((b"\n", b"\r")):
            self.no_final_newline += 1
        return text.replace("\r\n", "\n").replace("\r", "\n")

    def table(self, path: Path, sep: str = ",", header_lines: int = 0, numeric: bool = True,
              header_text: bool = False) -> None:
        """A delimited file read the way rawio.data_rows reads it."""
        text = self.text(path)
        if text is None:
            return
        lines = text.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        self.lines += len(lines)
        head, body = lines[:header_lines], lines[header_lines:]
        while len(self.header_fields) < len(head):
            self.header_fields.append(Counter())
        for i, line in enumerate(head):
            self.header_fields[i][len(line.split(sep))] += 1
            if header_text:
                self.header_text[line.strip()] += 1
        rows = 0
        pending_blank = 0
        for line in body:
            raw = line.split("//", 1)
            content = raw[0].strip()
            if not content:
                pending_blank += 1
                continue
            self.blank_inside += pending_blank
            pending_blank = 0
            rows += 1
            if len(raw) > 1:
                self.comment_tail_rows += 1
            cells = [c.strip() for c in content.split(sep)]
            self.fields[len(cells)] += 1
            if content.endswith(sep):
                self.trailing_delimiter_rows += 1
            if numeric and any(c and not _INT.match(c) for c in cells):
                self.non_integer_rows += 1
        self.blank_trailing += pending_blank
        self.data_rows += rows
        self.rows_per_file[rows] += 1

    def as_dict(self, family: bool) -> dict[str, Any]:
        out: dict[str, Any] = {
            "files": self.files, "bytes": self.bytes, "lines": self.lines,
            "data_rows": self.data_rows, "fields_per_row": _hist(self.fields),
            "quirks": {
                "encoding": _hist(self.encoding), "line_ends": _hist(self.line_ends),
                "no_final_newline": self.no_final_newline,
                "blank_lines_inside": self.blank_inside,
                "blank_lines_trailing": self.blank_trailing,
                "rows_with_comment_tail": self.comment_tail_rows,
                "rows_ending_with_delimiter": self.trailing_delimiter_rows,
                "rows_with_non_integer_cells": self.non_integer_rows,
            },
        }
        if family:
            out["rows_per_file"] = _hist(self.rows_per_file)
        if self.delimiters:
            out["delimiter_per_file"] = _hist(self.delimiters)
        if self.header_fields:
            out["header"] = {"lines": len(self.header_fields),
                             "fields_per_line": [_hist(c) for c in self.header_fields]}
            if self.header_text:
                out["header"]["text"] = sorted(self.header_text)
        return out


def _numbers(names: list[str]) -> dict[str, Any]:
    """Range of the first number in each file name, and the numbers missing inside it."""
    nums = sorted(int(m.group(1)) for n in names if (m := _NUMBERED.search(n)))
    if not nums:
        return {"min": None, "max": None, "missing": []}
    have = set(nums)
    return {"min": nums[0], "max": nums[-1],
            "missing": [n for n in range(nums[0], nums[-1] + 1) if n not in have]}


def _name_file(stats: Stats, path: Path) -> int:
    """A "|" or "," separated name file (Unit_Explanation, StageName); returns end markers."""
    text = stats.text(path)
    if text is None:
        return 0
    sep = "|" if "|" in text else ("," if "," in text else "none")
    stats.delimiters[sep] += 1
    lines = text.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
        stats.blank_trailing += 1
    stats.lines += len(lines)
    markers = 0
    rows = 0
    for line in lines:
        if not line.strip():
            stats.blank_inside += 1
            continue
        rows += 1
        parts = line.split(sep) if sep != "none" else [line]
        stats.fields[len(parts)] += 1
        if sep != "none" and line.rstrip().endswith(sep):
            stats.trailing_delimiter_rows += 1
        markers += sum(1 for p in parts if p.strip() == rawio.STAGE_NAME_END)
    stats.data_rows += rows
    stats.rows_per_file[rows] += 1
    return markers


def _stage_family(paths: list[Path]) -> dict[str, Any]:
    """Stage files of one published family, read the way rawio.stage_lines reads them."""
    stats = Stats()
    castle: Counter = Counter()
    stage_line: Counter = Counter()
    spawn_fields: Counter = Counter()
    spawns_per_file: Counter = Counter()
    lines_after_end = 0
    too_short = 0
    for path in paths:
        text = stats.text(path)
        if text is None:
            continue
        bodies = []
        for line in text.split("\n"):
            raw = line.split("//", 1)
            if len(raw) > 1 and raw[0].strip():
                stats.comment_tail_rows += 1
            if raw[0].strip():
                bodies.append(raw[0].strip())
        stats.lines += len(text.rstrip("\n").split("\n")) if text else 0
        stats.data_rows += len(bodies)
        if len(bodies) < 2:
            too_short += 1
            continue
        castle[len(bodies[0].split(","))] += 1
        stage_line[len(bodies[1].split(","))] += 1
        count = 0
        for i, body in enumerate(bodies[2:]):
            if not body[0].isdigit() or body.startswith("0,"):
                lines_after_end += len(bodies) - 2 - i - 1
                break
            count += 1
            cells = [c.strip() for c in body.split(",")]
            spawn_fields[len(cells)] += 1
            if body.endswith(","):
                stats.trailing_delimiter_rows += 1
            if any(c and not _INT.match(c) for c in cells):
                stats.non_integer_rows += 1
        spawns_per_file[count] += 1
    out = stats.as_dict(family=False)
    del out["fields_per_row"]
    out.update({"castle_line_fields": _hist(castle), "stage_line_fields": _hist(stage_line),
                "spawn_line_fields": _hist(spawn_fields),
                "spawn_lines_per_file": _hist(spawns_per_file),
                "lines_after_end_of_spawns": lines_after_end,
                "files_with_fewer_than_2_lines": too_short,
                "maps": len({rawio.STAGE_FILE_RE.match(p.name).group("map") for p in paths})})
    return out


def survey_folder(folder: Path, region: str) -> dict[str, Any]:
    """Structure facts for one version folder (DataLocal and resLocal)."""
    lang = rawio.REGION_LANG[region]
    data_local, res_local = folder / "DataLocal", folder / "resLocal"
    files: dict[str, Any] = {}
    dl_names = sorted(p.name for p in data_local.iterdir()) if data_local.is_dir() else []
    rl_names = sorted(p.name for p in res_local.iterdir()) if res_local.is_dir() else []

    for name in SINGLE_NUMERIC:
        path = data_local / name
        if not path.is_file():
            files[f"DataLocal/{name}"] = {"present": False}
            continue
        stats = Stats()
        if name in HEADER_FILES:
            stats.table(path, header_lines=HEADER_FILES[name], header_text=True)
        else:
            stats.table(path, header_lines=NUMERIC_HEADER_LINES.get(name, 0))
        files[f"DataLocal/{name}"] = dict(stats.as_dict(family=False), present=True)

    unit_names = [n for n in dl_names if rawio.UNIT_FILE_RE.match(n)]
    stats = Stats()
    for name in unit_names:
        stats.table(data_local / name)
    files["DataLocal/unitNNN.csv"] = dict(stats.as_dict(family=True),
                                          numbers=_numbers(unit_names))

    by_family: dict[str, list[Path]] = {}
    other: Counter = Counter()
    bad_names = []
    for name in dl_names:
        if not fnmatch.fnmatch(name, "stage*.csv"):
            continue
        match = rawio.STAGE_FILE_RE.match(name)
        prefix = re.match(r"^stage([A-Za-z]*)", name).group(1) or "(digits)"
        if match and match.group("family") in rawio.STAGE_FAMILIES:
            by_family.setdefault(match.group("family"), []).append(data_local / name)
        elif prefix in rawio.STAGE_FAMILIES:
            bad_names.append(name)
        else:
            other[prefix] += 1
    for family in rawio.STAGE_FAMILIES:
        paths = by_family.get(family, [])
        files[f"DataLocal/stage{family}<map>_<stage>.csv"] = (
            _stage_family(paths) if paths else {"files": 0})
    files["DataLocal/stage*.csv, not read"] = {
        "files_by_prefix": _hist(other),
        "files_of_a_read_family_with_an_unexpected_name": sorted(bad_names)}

    explanation = re.compile(rf"^Unit_Explanation\d+_{lang}\.csv$")
    ex_names = [n for n in rl_names if explanation.match(n)]
    stats = Stats()
    for name in ex_names:
        _name_file(stats, res_local / name)
    files[f"resLocal/Unit_Explanation<N>_{lang}.csv"] = dict(stats.as_dict(family=True),
                                                            numbers=_numbers(ex_names))

    enemy = res_local / "Enemyname.tsv"
    if enemy.is_file():
        stats = Stats()
        text = stats.text(enemy)
        if text is not None:
            lines = text.split("\n")
            if lines and lines[-1] == "":
                lines.pop()
            stats.lines = len(lines)
            stats.data_rows = sum(1 for line in lines if line.strip())
            stats.blank_inside = len(lines) - stats.data_rows
            stats.fields.update(len(line.split("\t")) for line in lines)
        out = stats.as_dict(family=False)
        out["quirks"]["blank_lines_counted_as_rows"] = out["quirks"].pop("blank_lines_inside")
        files["resLocal/Enemyname.tsv"] = dict(out, present=True, fields_split_on="tab")
    else:
        files["resLocal/Enemyname.tsv"] = {"present": False}

    stage_name = re.compile(rf"^StageName_([A-Za-z]+)_{lang}\.csv$")
    for name in rl_names:
        if stage_name.match(name):
            stats = Stats()
            markers = _name_file(stats, res_local / name)
            files[f"resLocal/{name}"] = dict(stats.as_dict(family=False), end_markers=markers)
    return {"region": region, "files": dict(sorted(files.items()))}


def survey_input(input_dir: Path) -> dict[str, Any]:
    """Survey every folder of a fetched input (fetch_manifest.json)."""
    manifest = fetch.load_manifest(input_dir)
    folders = {}
    for name in manifest["folders"]:
        parsed = rawio.parse_folder_name(name)
        if parsed is None:
            raise fetch.FetchError(f"fetch_manifest.json names {name!r}, not a folder name such "
                                   "as 15.6.1en")
        version, region = parsed
        path = fetch.folder_path(input_dir, manifest, name)
        if not (path / "DataLocal").is_dir():
            raise fetch.FetchError(f"{path} has no DataLocal folder")
        entry = survey_folder(path, region)
        entry["game_version"] = version
        folders[name] = entry
    return {
        "schema_version": SCHEMA_VERSION,
        "what": ("Structure of every raw file bc-dataset's parser reads, per version folder: "
                 "counts, fields per row, header rows of the option files and format quirks. "
                 "No data values."),
        "source": {k: manifest.get(k) for k in ("source_name", "source_repo", "source_commit",
                                                "retrieved_utc")},
        "parser_files": [f"{sub}/{pattern}" for sub, pattern in rawio.PARSER_FILES],
        "folders": dict(sorted(folders.items(), key=lambda kv: _sort(kv[0]))),
    }


def to_json(doc: dict[str, Any]) -> str:
    """The survey as JSON text. Keys keep the order they were built in, which is fixed, so
    histograms read in numeric order; the same input gives the same bytes."""
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def _sort(name: str) -> tuple[str, tuple[int, ...]]:
    version, region = rawio.parse_folder_name(name)
    return region, rawio.version_key(version)
