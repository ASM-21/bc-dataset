"""Command line for the bc-dataset pipeline.

Exit codes: 0 ok, 1 a validation gate failed (nothing should be published),
2 a setup or input problem (missing folder, bad raw file), 3 the requested
source is disabled, 4 the upstream answered HTTP 403 or 429 (stopped, not
retried; wait before the next run).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from . import (
    __version__,
    crosscheck,
    fetch,
    golden,
    pipeline,
    rawio,
    release,
    schemagen,
    survey,
    validate,
    writers,
)
from .build import BuildError
from .registry import DEFAULT_PATH, ROOT, RegistryError
from .registry import load as load_registry

EPILOG = """examples:
  bc-dataset run --input fixtures/SYNTHETIC_bcdata --work /tmp/bcds-demo
  bc-dataset fetch --source github-mirror --dest .cache/bcdata --commit ce139aac
  bc-dataset fetch --source forgejo --dest .cache/forgejo --select newest
  bc-dataset upstream --source forgejo
  bc-dataset survey --input .cache/forgejo --out build/survey.json
  bc-dataset build --input .cache/bcdata --out build/tables --state data/state
  bc-dataset validate --out build/tables --state data/state
  bc-dataset release --out build/tables --dist dist --latest LATEST.json
  bc-dataset match-tables --out build/tables --reference data/handover
  bc-dataset schemas --check

exit codes: 0 ok, 1 a validation gate failed, 2 setup or input problem, 3 source disabled,
  4 upstream answered HTTP 403 or 429 (stopped without retrying)
"""


def _err(what: str, why: str, todo: str, code: int) -> int:
    print(f"error: {what}\nwhy: {why}\nwhat to do: {todo}", file=sys.stderr)
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bc-dataset",
        description="Build interpreted Battle Cats data tables from BCData version folders.",
        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", action="version", version=f"bc-dataset {__version__}")
    parser.add_argument("--registry", type=Path, default=DEFAULT_PATH, help=argparse.SUPPRESS)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("fetch", help="get BCData version folders (Forgejo or the GitHub copy)")
    p.add_argument("--source", choices=["github-mirror", "forgejo"], default="github-mirror",
                   help="forgejo: the live upstream, by git (docs/LIVE_DATA.md); github-mirror: "
                        "the stale GitHub copy (default)")
    p.add_argument("--dest", type=Path, required=True, help="empty folder to fetch into")
    p.add_argument("--commit", default="HEAD",
                   help="commit to read (default HEAD; for forgejo HEAD or a full commit id)")
    p.add_argument("--region", action="append", choices=sorted(rawio.REGION_LANG),
                   help="limit to these regions (repeatable)")
    p.add_argument("--select", choices=list(fetch.SELECTIONS), default="newest",
                   help="forgejo only: the newest version per region (default), or all")
    p.add_argument("--min-version", help="forgejo only: leave out versions older than this")

    p = sub.add_parser("survey", help="describe the shape of every raw file the parser reads")
    p.add_argument("--input", type=Path, required=True, help="folder with fetch_manifest.json")
    p.add_argument("--out", type=Path, required=True, help="JSON file to write")

    p = sub.add_parser("build", help="build all tables from a fetched folder")
    p.add_argument("--input", type=Path, required=True, help="folder with fetch_manifest.json")
    p.add_argument("--out", type=Path, required=True, help="output folder for the tables")
    p.add_argument("--state", type=Path, help="state folder for first_seen_version")
    p.add_argument("--folder", action="append",
                   help="build only this version folder of the input, such as 15.6.1en "
                        "(repeatable; one per region)")

    p = sub.add_parser("validate", help="run the sanity gates on a build")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--state", type=Path, help="state of the previous build (row counts, hashes)")
    p.add_argument("--regional-differences", type=Path,
                   default=ROOT / "registry" / "regional_differences.yml")
    p.add_argument("--report", type=Path, help="write the failures as JSON to this file")

    p = sub.add_parser("upstream", help="has BCData moved since LATEST.json? (one git ls-remote)")
    p.add_argument("--source", choices=["github-mirror", "forgejo"], default="github-mirror",
                   help="forgejo: the live upstream, which the scheduled build reads (D-68); "
                        "github-mirror: the stale GitHub copy (default)")
    p.add_argument("--latest", type=Path, default=ROOT / "LATEST.json")
    p.add_argument("--github-output", type=Path, help="append changed=... and head=... here")

    p = sub.add_parser("release", help="package release assets (never uploads)")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--dist", type=Path, required=True)
    p.add_argument("--latest", type=Path, help="LATEST.json to update")
    p.add_argument("--published", action="store_true",
                   help="record asset URLs in LATEST.json (only after a real upload)")

    p = sub.add_parser("samples", help="write the first 20 rows of each table")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--samples", type=Path, required=True)
    p.add_argument("--summary", type=Path, help="also write a row-count summary CSV")

    p = sub.add_parser("save-state", help="save state after a build passed validation")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--state", type=Path, required=True)

    p = sub.add_parser("run", help="build, validate and package in one go (dry run)")
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--work", type=Path, required=True, help="scratch folder for tables and dist")

    p = sub.add_parser("match-tables",
                       help="check that a build's tables equal recorded ones (launch, D-72)")
    p.add_argument("--out", type=Path, required=True, help="the build to check")
    p.add_argument("--reference", type=Path, default=ROOT / "data" / "handover",
                   help="folder with <region>/_versions.csv (default: data/handover, the "
                        "handed-over zips)")

    p = sub.add_parser("golden", help="check tests/golden cases against a full build")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--cases", type=Path, default=ROOT / "tests" / "golden")

    p = sub.add_parser("crosscheck", help="compare a build with battlecatsinfo tables")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--battlecatsinfo", type=Path, required=True,
                   help="data/ folder of a battlecatsinfo checkout at the pinned commit")
    p.add_argument("--write", type=Path, help="YAML file for the result")
    p.add_argument("--write-stages", type=Path,
                   help="YAML file for the stage comparison (stages, stage_spawns, names)")
    p.add_argument("--input", type=Path,
                   help="the fetched folder the build was made from; adds the map-number link "
                        "evidence (map_links) to the stage comparison")

    p = sub.add_parser("schemas", help="write or check schemas generated from the registry")
    p.add_argument("--check", action="store_true")

    args = parser.parse_args(argv)
    if not args.registry.is_file():
        return _err(f"no column registry at {args.registry}",
                    "the pipeline reads registry/, schemas/ and docs/ from a clone of the repo, "
                    "and they are not installed with the package",
                    "run bc-dataset from the root folder of a clone of "
                    "https://github.com/ASM-21/bc-dataset", 2)
    try:
        registry = load_registry(args.registry)
        return _dispatch(args, registry)
    except RegistryError as exc:
        return _err(f"the registry is not valid: {exc}", "registry/columns.yml breaks a rule",
                    "fix the entry named above", 2)
    except fetch.StopFetching as exc:
        return _err(str(exc), "the upstream refused or rate-limited the request",
                    "do not rerun at once; see docs/LIVE_DATA.md", 4)
    except fetch.FetchError as exc:
        code = 3 if "disabled" in str(exc) else 2
        return _err(str(exc), "the source could not be read", "see docs/MAINTAINING.md", code)
    except (BuildError, rawio.RawFormatError) as exc:
        return _err(f"cannot build: {exc}", "a raw file is missing or not in the expected shape",
                    "check the input folder; upstream may have changed its format", 2)
    except FileNotFoundError as exc:
        return _err(f"missing file: {exc.filename}", "an input or output folder is incomplete",
                    "run the earlier pipeline step first (fetch, build, validate, release)", 2)


def _raw_folder(input_dir: Path | None, region_dir: Path) -> Path | None:
    """DataLocal of the fetched folder that a region build was made from, if given."""
    if input_dir is None:
        return None
    manifest = fetch.load_manifest(input_dir)
    region, version = region_dir.name.split("-", 1)
    return fetch.folder_path(input_dir, manifest, f"{version}{region}") / "DataLocal"


def _commit(region_dir: Path) -> str:
    prov = json.loads((region_dir / "PROVENANCE.json").read_text(encoding="utf-8"))
    return prov["source"]["source_commit"]


def _dispatch(args: argparse.Namespace, registry) -> int:
    if args.command == "fetch":
        if args.source == "forgejo":
            manifest = fetch.fetch_forgejo(args.dest, args.commit, args.region, args.select,
                                           args.min_version)
            names = ", ".join(manifest["folders"])
            print(f"fetched {len(manifest['folders'])} folder(s) ({names}) "
                  f"at {manifest['source_commit']}")
            return 0
        if args.select != "newest" or args.min_version:
            return _err("--select and --min-version work only with --source forgejo",
                        "the GitHub copy holds one version per region (latest.txt)",
                        "drop those options, or use --source forgejo", 2)
        commit = fetch.remote_head() if args.commit == "HEAD" else args.commit
        manifest = fetch.fetch_mirror(args.dest, commit, args.region)
        print(f"fetched {', '.join(manifest['folders'])} at {manifest['source_commit']}")
        return 0
    if args.command == "survey":
        doc = survey.survey_input(args.input)
        changed = writers.write_text_if_changed(args.out, survey.to_json(doc))
        print(f"survey: {len(doc['folders'])} folder(s); {args.out} "
              f"{'written' if changed else 'unchanged'}")
        return 0
    if args.command == "upstream":
        # Read the module attribute at call time, so tests can point it at a local repository.
        repo = fetch.FORGEJO_REPO if args.source == "forgejo" else fetch.MIRROR_REPO
        head = fetch.remote_head(repo)
        latest = json.loads(args.latest.read_text(encoding="utf-8")) if args.latest.is_file() \
            else {"regions": {}}
        known = {r["source_commit"] for r in latest["regions"].values()}
        repos = {r.get("source_repo") for r in latest["regions"].values()}
        # A LATEST.json built from the other source counts as a change, whatever its commits.
        changed = known != {head} or repos != {repo}
        print(f"{args.source} HEAD {head}; LATEST.json built from {sorted(known) or 'nothing'}; "
              f"changed={str(changed).lower()}")
        if args.github_output:
            with args.github_output.open("a", encoding="utf-8") as handle:
                handle.write(f"changed={str(changed).lower()}\nhead={head}\n")
        return 0
    if args.command == "build":
        results = pipeline.build_all(args.input, args.out, registry, args.state, args.folder)
        for region, (version, _path, tables) in sorted(results.items()):
            counts = ", ".join(f"{k} {len(v)}" for k, v in tables.items())
            print(f"built {region} {version}: {counts}")
        return 0
    if args.command == "validate":
        warnings: list[str] = []
        fails = pipeline.validate_all(args.out, registry, args.state, args.regional_differences,
                                      warnings)
        for w in warnings:
            print(f"warning: {w}", file=sys.stderr)
        for f in fails:
            print(f"FAIL [{f.key}] {f.message}", file=sys.stderr)
        if args.report:
            args.report.write_text(json.dumps([{"key": f.key, "message": f.message}
                                               for f in fails], indent=2) + "\n",
                                   encoding="utf-8")
        if fails:
            print(f"validate: {len(fails)} gate failure(s). Nothing should be published.",
                  file=sys.stderr)
            return 1
        print("validate: all gates passed")
        return 0
    if args.command == "release":
        entries = pipeline.release_all(args.out, args.dist, args.registry,
                                       ROOT / "docs" / "DATA_DICTIONARY.md")
        for e in entries:
            print(f"packaged {e['tag']}: {e['asset_name']} sha256 {e['asset_sha256']}")
        if args.latest:
            previous = (json.loads(args.latest.read_text(encoding="utf-8"))
                        if args.latest.is_file() else None)
            data = release.latest_json(entries, args.published, previous)
            text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
            if not args.latest.is_file() or args.latest.read_text(encoding="utf-8") != text:
                args.latest.write_text(text, encoding="utf-8")
                print(f"updated {args.latest}")
        return 0
    if args.command == "samples":
        changed = pipeline.write_samples(args.out, args.samples, registry)
        if args.summary:
            pipeline.write_summary(args.out, args.summary, registry)
        print(f"samples: {len(changed)} file(s) changed")
        return 0
    if args.command == "save-state":
        changed = pipeline.save_state(args.out, args.state, registry)
        print(f"state: {len(changed)} file(s) changed")
        return 0
    if args.command == "run":
        out = args.work / "tables"
        dist = args.work / "dist"
        pipeline.build_all(args.input, out, registry, None)
        fails = pipeline.validate_all(out, registry, None,
                                      ROOT / "registry" / "regional_differences.yml")
        for f in fails:
            print(f"FAIL [{f.key}] {f.message}", file=sys.stderr)
        if fails:
            return 1
        for e in pipeline.release_all(out, dist, registry.path,
                                      ROOT / "docs" / "DATA_DICTIONARY.md"):
            print(f"{e['tag']}: {Path(e['zip_path']).name} ok")
        return 0
    if args.command == "match-tables":
        problems, summary = pipeline.match_tables(args.out, args.reference)
        for line in summary:
            print(line)
        if problems:
            for line in problems:
                print(f"DIFFERS {line}", file=sys.stderr)
            return _err(f"{len(problems)} table(s) differ from {args.reference}",
                        "the build does not hold the same tables as the reference",
                        "do not publish; report the differences (docs/FIRST_RUN_CHECKLIST.md "
                        "item 15)", 1)
        return 0
    if args.command == "golden":
        builds = {}
        for d in sorted(p for p in args.out.iterdir() if p.is_dir()):
            region, version = d.name.split("-", 1)
            builds[region] = (version, validate.load_build(d, registry))
        cases = golden.load_cases(args.cases)
        if not cases:
            print(f"no golden cases in {args.cases}; nothing to compare. How to record one: "
                  "docs/HUMAN_VERIFICATION.md")
            return 0
        counts = {"pass": 0, "fail": 0, "skip": 0}
        for path, case in cases:
            if case["region"] not in builds:
                res = golden.Result(path.name, "skip",
                                    f"no build for region {case['region']} in {args.out}")
            else:
                version, tables = builds[case["region"]]
                res = golden.check_case(path, case, case["region"], version, tables)
            counts[res.outcome] += 1
            print(f"{res.outcome.upper():4} {res.path}: {res.detail}")
        print(f"golden: {counts['pass']} passed, {counts['fail']} failed, {counts['skip']} waiting "
              "for a build of their own region and game version")
        failed = counts["fail"]
        return 1 if failed else 0
    if args.command == "crosscheck":
        results = [crosscheck.compare(d, args.battlecatsinfo, registry)
                   for d in sorted(p for p in args.out.iterdir() if p.is_dir())]
        doc = {"schema_version": "1.0.0",
               "what": "Value-by-value comparison of this dataset with battlecatsinfo's tables.",
               "battlecatsinfo_repo": "https://github.com/battlecatsinfo/battlecatsinfo.github.io",
               "battlecatsinfo_commit": crosscheck.BCI_COMMIT,
               "battlecatsinfo_versions": "JP 15.7.1 and TW 15.5 (data/config.json)",
               "source_commits": sorted({_commit(d) for d in args.out.iterdir() if d.is_dir()}),
               "caveat": crosscheck.CAVEAT,
               "results": results}
        text = yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100)
        if args.write_stages:
            dirs = sorted(p for p in args.out.iterdir() if p.is_dir())
            sdoc = dict(doc, what=("Value-by-value comparison of the stage tables and stage names "
                                   "with battlecatsinfo's stage.tsv."),
                        results=[crosscheck.compare_stages(d, args.battlecatsinfo, registry,
                                                           _raw_folder(args.input, d))
                                 for d in dirs])
            args.write_stages.write_text(
                yaml.safe_dump(sdoc, sort_keys=False, allow_unicode=True, width=100),
                encoding="utf-8")
            print(f"wrote {args.write_stages}")
        if args.write:
            args.write.write_text(text, encoding="utf-8")
            print(f"wrote {args.write}")
        else:
            print(text)
        return 0
    if args.command == "schemas":
        stale = schemagen.write_or_check(registry, ROOT / "schemas", args.check)
        if args.check and stale:
            return _err(f"schemas out of date: {', '.join(stale)}",
                        "registry/columns.yml changed after the schemas were generated",
                        "run `bc-dataset schemas` and commit the result", 1)
        print("schemas: " + ("current" if not stale else f"wrote {len(stale)} file(s)"))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
