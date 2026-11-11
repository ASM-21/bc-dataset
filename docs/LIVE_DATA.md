# Live data from BCData on Forgejo

How bc-dataset reads current game versions from fieryhenry's BCData on his Forgejo, and the exact commands a GitHub Actions runner uses for the survey and the live build. Decisions: D-57 (his agreement, the credit, the route), D-58 (the fetch), D-59 (the survey).

Credit, in the words BCData's maintainer suggested: game data sourced from [BCData](https://git.battlecatsmodding.org/fieryhenry/BCData) which is hosted by [fieryhenry](https://codeberg.org/fieryhenry).

## What the fetch does, and does not do

- One `git fetch --filter=blob:none --depth 1` of one commit (HEAD unless `--commit` names a full commit id). This brings the commit and its trees, no file contents.
- The version folders are listed from those trees (`game_data/<region>/<version>/`). latest.txt is not read (Forgejo has none), and neither is metadata.json.
- One sparse checkout of only the files the parser reads (`PARSER_FILES` in src/bc_dataset/rawio.py), in only the chosen version folders. git fetches them in one batch; a file that is the same in many versions is fetched once.
- The User-Agent is `bc-dataset (+https://github.com/ASM-21/bc-dataset)`. Every other git call runs with `GIT_NO_LAZY_FETCH=1` (honoured by git 2.44 and later), so nothing else is requested. Nothing is retried.
- An HTTP 403 or 429 stops the run at once with exit code 4. Do not rerun at once; wait at least a day, and read the maintainer's notes if it repeats.
- No web path is used: no raw, source view, archive, API or release URL. The host's robots.txt disallows those for every user agent; git's own fetch paths are not listed, and a git fetch is what the message to the maintainer described (docs/RECON.md section 3b).
- His GitLab mirror is not used: gitlab.com's robots.txt disallows the paths it sits on (D-57).

## Commands for GitHub Actions

The runner checks out this repo, installs uv 0.11.32 and Python 3.12, and runs the blocks below from the repo root. Each block keeps going after a failing step so that its logs and reports are always written, and ends with the exit codes in `$OUT/exit_codes.txt`. Exit codes: 0 ok, 1 a gate failed, 2 an input or format problem (for example a raw file layout the parser does not know yet), 4 the host answered 403 or 429.

### Setup (both jobs)

```sh
git --version
uv sync --frozen
```

### Job 1: survey of every version from 14.7.0 on, all four regions

```sh
OUT=out/survey
mkdir -p "$OUT"
uv run --frozen bc-dataset fetch --source forgejo --dest .cache/forgejo-all \
  --select all --min-version 14.7.0 > "$OUT/fetch.log" 2>&1
echo "fetch $?" > "$OUT/exit_codes.txt"
cp .cache/forgejo-all/fetch_manifest.json "$OUT/fetch_manifest.json" 2>/dev/null
uv run --frozen bc-dataset survey --input .cache/forgejo-all \
  --out "$OUT/survey.json" > "$OUT/survey.log" 2>&1
echo "survey $?" >> "$OUT/exit_codes.txt"
```

Commit back: the whole `out/survey/` folder (survey.json, fetch_manifest.json, fetch.log, survey.log, exit_codes.txt). None of it holds game values: the manifest lists commits, folder names and versions, and the survey holds counts, field counts, the column-name header rows of Map_option.csv, Stage_option.csv and Charagroup.csv, and format quirks (D-59). Do not commit `.cache/`.

### Job 2: full build and validation of the newest version per region

```sh
OUT=out/live-build
mkdir -p "$OUT"
uv run --frozen bc-dataset fetch --source forgejo --dest .cache/forgejo \
  --select newest > "$OUT/fetch.log" 2>&1
echo "fetch $?" > "$OUT/exit_codes.txt"
cp .cache/forgejo/fetch_manifest.json "$OUT/fetch_manifest.json" 2>/dev/null
uv run --frozen bc-dataset build --input .cache/forgejo --out "$OUT/tables" \
  > "$OUT/build.log" 2>&1
echo "build $?" >> "$OUT/exit_codes.txt"
uv run --frozen bc-dataset validate --out "$OUT/tables" \
  --report "$OUT/gate_report.json" > "$OUT/validate.log" 2>&1
echo "validate $?" >> "$OUT/exit_codes.txt"
uv run --frozen bc-dataset validate --out "$OUT/tables" --state data/state \
  --report "$OUT/gate_report_vs_14.7.json" > "$OUT/validate_vs_14.7.log" 2>&1
echo "validate_vs_state $?" >> "$OUT/exit_codes.txt"
uv run --frozen bc-dataset release --out "$OUT/tables" --dist "$OUT/dist" \
  > "$OUT/release.log" 2>&1
echo "release $?" >> "$OUT/exit_codes.txt"
uv run --frozen bc-dataset samples --out "$OUT/tables" --samples "$OUT/samples" \
  --summary "$OUT/row_counts.csv" > "$OUT/samples.log" 2>&1
echo "samples $?" >> "$OUT/exit_codes.txt"
```

Commit back: `out/live-build/` without `tables/` (the logs, exit_codes.txt, fetch_manifest.json, gate_report*.json, row_counts.csv, samples/ and dist/, whose zips are dev-only release assets of derived tables, never raw files). The first validation has no previous state; the second compares with the committed 14.7.0 and 15.0.0 state, so its row-count and changed-share gates are expected to fail across that many versions and are read as information, not as a verdict.

Expected today: the build stops with exit code 2 at Map_option.csv if the newest versions use the newer layout (an 18-cell line; BCU commit b0eeed9; audit 3, A3-M2). That stop is the fail-closed behaviour; the parser changes for the new layouts come after the survey (milestone L2).

## After the runs

- Read `survey.json` version by version: field counts per file show where columns were added (for example Map_option.csv going from 17 to 18 fields, t_unit.csv rows growing past 110 cells), header rows show renamed columns, and quirks show encoding or delimiter changes.
- Every parser change cites its source (BCU at a pinned commit, the file's own header row) in registry/columns.yml, as for every other column.
- The scheduled build workflow keeps reading the GitHub copy until a live build has passed every gate; switching it is a separate, recorded change.
