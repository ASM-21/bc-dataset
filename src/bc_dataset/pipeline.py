"""Glue for the build, validate, sample and release steps used by the CLI."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

from . import build, fetch, output, rawio, release, state, validate, writers
from .registry import Registry
from .tables import ALL_TABLE_NAMES, SCHEMA_VERSION, column_order

SAMPLE_ROWS = 20
# Per region build: how the Stage_option.csv rules were used (not part of the release zip).
COVERAGE_FILE = "coverage.json"
# Per region build: units whose picture book count is above their stat file's rows (D-66).
FORMS_FILE = "forms_beyond_stat_file.json"


def build_all(input_dir: Path, out_root: Path, registry: Registry, state_dir: Path | None,
              only: list[str] | None = None
              ) -> dict[str, tuple[str, Path, dict[str, list[dict]]]]:
    """Build every folder listed in the input's fetch_manifest.json (or only the named ones).

    Returns region -> (game_version, region build dir, tables).
    """
    manifest = fetch.load_manifest(input_dir)
    if only:
        missing = sorted(set(only) - set(manifest["folders"]))
        if missing:
            raise build.BuildError(f"the input has no folder {', '.join(missing)}; it has "
                                   f"{', '.join(manifest['folders'])}")
        manifest = dict(manifest, folders=[f for f in manifest["folders"] if f in only])
    by_region: dict[str, list[str]] = {}
    for folder_name in manifest["folders"]:
        parsed = rawio.parse_folder_name(folder_name)
        if parsed is not None:
            by_region.setdefault(parsed[1], []).append(folder_name)
    several = {r: names for r, names in by_region.items() if len(names) > 1}
    if several:
        raise build.BuildError(
            f"the input holds more than one version for {', '.join(sorted(several))}; a build "
            "makes one version per region (fetch with --select newest, or use `bc-dataset "
            "survey` for many versions)")
    results = {}
    for folder_name in manifest["folders"]:
        folder = build.SourceFolder.from_path(fetch.folder_path(input_dir, manifest, folder_name),
                                              folder_name)
        previous = state.load(state_dir, folder.region) if state_dir else None
        first_seen = state.merged_first_seen(previous, folder.game_version)
        tables = build.build_region(folder, registry, first_seen)
        source = output.SourceInfo(
            source_name=manifest["source_name"], source_repo=manifest["source_repo"],
            source_commit=manifest["source_commit"], source_folder=folder_name,
            retrieved_utc=manifest["retrieved_utc"])
        cells = build.header_cells(folder.path, registry)
        region_dir = output.write_region(out_root, registry, folder.region, folder.game_version,
                                         tables, source, cells)
        _rows, coverage = build.stage_restriction_rows(folder.path / "DataLocal", registry,
                                                       tables["stages"])
        writers.write_text_if_changed(region_dir / COVERAGE_FILE, writers.json_text(coverage))
        beyond = build.forms_beyond_stat_file(folder.path / "DataLocal")
        writers.write_text_if_changed(region_dir / FORMS_FILE,
                                      writers.json_text({"units": beyond}))
        results[folder.region] = (folder.game_version, region_dir, tables)
    return results


def validate_all(out_root: Path, registry: Registry, state_dir: Path | None,
                 regional_differences: Path, warnings: list[str] | None = None
                 ) -> list[validate.Failure]:
    fails: list[validate.Failure] = []
    builds = {}
    for region_dir in sorted(p for p in out_root.iterdir() if p.is_dir()):
        region, version = region_dir.name.split("-", 1)
        previous = state.load(state_dir, region) if state_dir else None
        fails += validate.check_region(region_dir, registry, previous)
        builds[region] = (version, validate.load_build(region_dir, registry))
    fails += validate.check_regions(builds, regional_differences, warnings)
    return fails


def _commit(region_dir: Path) -> str:
    prov = json.loads((region_dir / "PROVENANCE.json").read_text(encoding="utf-8"))
    return prov["source"]["source_commit"]


def write_samples(out_root: Path, samples_dir: Path, registry: Registry) -> list[Path]:
    """First 20 rows of every table per region, as CSV and JSON."""
    changed = []
    for region_dir in sorted(p for p in out_root.iterdir() if p.is_dir()):
        region, version = region_dir.name.split("-", 1)
        tables = validate.load_build(region_dir, registry)
        for name in ALL_TABLE_NAMES:
            rows = tables[name][:SAMPLE_ROWS]
            cols = column_order(registry, name)
            base = samples_dir / region
            if writers.write_text_if_changed(base / f"{name}.csv", writers.csv_text(cols, rows)):
                changed.append(base / f"{name}.csv")
            payload = {"schema_version": SCHEMA_VERSION, "table": name, "region": region,
                       "game_version": version, "rows": rows}
            if writers.write_text_if_changed(base / f"{name}.json", writers.json_text(payload)):
                changed.append(base / f"{name}.json")
    return changed


# Tables whose content may differ between two builds of the same data: _columns is metadata
# from the registry (D-69 changed it), and _versions holds the retrieval time and the hashes.
MATCH_IGNORED = {"_columns"}


def _versions_rows(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return {r["table"]: r for r in csv.DictReader(handle)}


def match_tables(out_root: Path, reference: Path) -> tuple[list[str], list[str]]:
    """Compare a build's tables with recorded ones, by row count and CSV SHA-256 (D-72).

    reference holds <region>/_versions.csv, for example data/handover/ (the handed-over zips'
    own _versions tables). Every region of the reference must be in the build, on the same game
    version, with every table except those in MATCH_IGNORED equal. PROVENANCE.json, retrieval
    times and _columns are not compared. Returns (problems, one summary line per region).
    """
    problems: list[str] = []
    summary: list[str] = []
    built = {p.name.split("-", 1)[0]: p for p in out_root.iterdir() if p.is_dir()}
    regions = sorted(p.name for p in reference.iterdir() if (p / "_versions.csv").is_file())
    if not regions:
        return [f"{reference} holds no <region>/_versions.csv"], summary
    for region in regions:
        want = _versions_rows(reference / region / "_versions.csv")
        if region not in built:
            problems.append(f"{region}: no build of this region in {out_root}")
            continue
        got = _versions_rows(built[region] / "csv" / "_versions.csv")
        before = len(problems)
        for table in sorted((set(want) | set(got)) - MATCH_IGNORED):
            w, g = want.get(table), got.get(table)
            if w is None or g is None:
                problems.append(f"{region}: table {table} is only in the "
                                f"{'build' if w is None else 'reference'}")
            elif w["game_version"] != g["game_version"]:
                problems.append(f"{region}: {table} is game version {g['game_version']}, the "
                                f"reference {w['game_version']}")
            elif (w["rows"], w["csv_sha256"]) != (g["rows"], g["csv_sha256"]):
                problems.append(f"{region}: {table} differs ({g['rows']} rows, sha256 "
                                f"{g['csv_sha256'][:12]}; reference {w['rows']} rows, "
                                f"{w['csv_sha256'][:12]})")
        if len(problems) == before:
            n = len(set(want) - MATCH_IGNORED)
            summary.append(f"{region}: all {n} tables equal the reference "
                           f"({next(iter(want.values()))['game_version']})")
    return problems, summary


def summary_rows(out_root: Path, registry: Registry) -> list[dict[str, Any]]:
    rows = []
    for region_dir in sorted(p for p in out_root.iterdir() if p.is_dir()):
        tables = validate.load_build(region_dir, registry)
        for r in tables["_versions"]:
            rows.append({k: r[k] for k in ("region", "game_version", "table", "rows",
                                           "source_commit")})
    return rows


def write_summary(out_root: Path, path: Path, registry: Registry) -> bool:
    rows = summary_rows(out_root, registry)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["region", "game_version", "table", "rows",
                                        "source_commit"], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return writers.write_text_if_changed(path, buf.getvalue())


def save_state(out_root: Path, state_dir: Path, registry: Registry) -> list[Path]:
    changed = []
    for region_dir in sorted(p for p in out_root.iterdir() if p.is_dir()):
        region, version = region_dir.name.split("-", 1)
        tables = validate.load_build(region_dir, registry)
        cov_path = region_dir / COVERAGE_FILE
        coverage = json.loads(cov_path.read_text(encoding="utf-8")) if cov_path.is_file() else None
        forms_path = region_dir / FORMS_FILE
        beyond = (json.loads(forms_path.read_text(encoding="utf-8"))["units"]
                  if forms_path.is_file() else None)
        changed += state.save(state_dir, region, version, _commit(region_dir), tables, coverage,
                              beyond)
    return changed


def release_all(out_root: Path, dist: Path, registry_path: Path, dictionary: Path
                ) -> list[dict[str, Any]]:
    return [release.package(region_dir, dist, registry_path, dictionary)
            for region_dir in sorted(p for p in out_root.iterdir() if p.is_dir())]
