# Live data from BCData on Forgejo

How bc-dataset reads current game versions from fieryhenry's BCData on his Forgejo, and the exact commands a GitHub Actions runner uses for the survey and the live build. Decisions: D-57 (his agreement, the credit, the route), D-58 (the fetch), D-59 (the survey).

Credit, in the words BCData's maintainer suggested: game data sourced from [BCData](https://git.battlecatsmodding.org/fieryhenry/BCData) which is hosted by [fieryhenry](https://codeberg.org/fieryhenry).

## What the fetch does, and does not do

- One `git fetch --filter=blob:none --depth 1` of one commit (HEAD unless `--commit` names a full commit id). This brings the commit and its trees, no file contents.
- The version folders are listed from those trees (`game_data/<region>/<version>/`). latest.txt is not read (Forgejo has none), and neither is metadata.json.
- One sparse checkout of only the files the parser reads (`PARSER_FILES` in src/bc_dataset/rawio.py), in only the chosen version folders. git fetches them in one batch; a file that is the same in many versions is fetched once.
- The User-Agent is `bc-dataset (+https://github.com/ASM-21/bc-dataset)`. Every other git call runs with `GIT_NO_LAZY_FETCH=1` (honoured by git 2.44 and later), so nothing else is requested. Nothing is retried.
- An HTTP 403 or 429 stops the run at once with exit code 4. Do not rerun at once; wait at least a day, and read the maintainer's notes if it repeats.
- How often: the suite's scheduled reads of his Forgejo total two a day, as he was told (at most twice a day). bc-dataset's build workflow runs once a day at 05:41 UTC and bc-changes once a day at 17:41 UTC; each run makes one `git ls-remote`, and fetches only if Forgejo moved (D-75). Runs started by hand come on top; keep them rare.
- The build workflow checks for git 2.44 or later before it reads Forgejo, and stops if git is older, because older git ignores `GIT_NO_LAZY_FETCH` (D-74).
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
git clone --quiet --filter=blob:none --no-checkout \
  https://github.com/battlecatsinfo/battlecatsinfo.github.io .cache/bci
git -C .cache/bci sparse-checkout set --no-cone /data/
git -C .cache/bci checkout --quiet 4baf8c1b468230a14f9350d646f60d888e3fe75d
uv run --frozen bc-dataset crosscheck --out "$OUT/tables" --battlecatsinfo .cache/bci/data \
  --input .cache/forgejo --write "$OUT/battlecatsinfo_crosscheck.yml" \
  --write-stages "$OUT/battlecatsinfo_stage_crosscheck.yml" > "$OUT/crosscheck.log" 2>&1
echo "crosscheck $?" >> "$OUT/exit_codes.txt"
grep -hE '^en,[^,]*,en,unit_form,(76|324),' "$OUT"/tables/en-*/csv/names.csv \
  > "$OUT/name_checks.csv"
```

Commit back: `out/live-build/` without `tables/` (the logs, exit_codes.txt, fetch_manifest.json, gate_report*.json, row_counts.csv, samples/, the two battlecatsinfo comparison files, name_checks.csv (the en form names of units 76 and 324, which a wiki spot check found renamed after 14.7.0, D-65), and dist/, whose zips are dev-only release assets of derived tables, never raw files). The battlecatsinfo comparison (its tables are jp 15.7.1 and tw 15.5) is what shows that the cells read from the newer unit and enemy files did not move (D-63); it is read before any release. The first validation has no previous state; the second compares with the committed state. When job 2 first ran (run 43120088043) that state was the GitHub copy's 14.7.0 and 15.0.0 build, so its row-count and changed-share gates could fail across that many versions and were read as information, not as a verdict; since D-68 the committed state is the live build itself.

Since D-63 the parser reads every Map_option.csv layout seen in the survey (since D-77 also jp 16.0.x's 21-cell layout, from the survey of 2026-11-30 at Forgejo 2e46e56), so the build is expected to get through all four regions; a gate failure is still possible on data it has not seen (for example new regional differences), and fails closed.

### Job 3 (optional): build and validate every version, as a parser check

This shows the parser accepts all 55 version folders, not only the newest (D-64). It publishes nothing and needs no previous state.

```sh
OUT=out/every-version
mkdir -p "$OUT"
uv run --frozen bc-dataset fetch --source forgejo --dest .cache/forgejo-all \
  --select all --min-version 14.7.0 > "$OUT/fetch.log" 2>&1
echo "fetch $?" > "$OUT/exit_codes.txt"
for name in $(python3 -c "import json; print(' '.join(json.load(open('.cache/forgejo-all/fetch_manifest.json'))['folders']))"); do
  uv run --frozen bc-dataset build --input .cache/forgejo-all --folder "$name" \
    --out "$OUT/tables-$name" > "$OUT/build-$name.log" 2>&1
  echo "build $name $?" >> "$OUT/exit_codes.txt"
  uv run --frozen bc-dataset validate --out "$OUT/tables-$name" \
    --report "$OUT/gates-$name.json" > "$OUT/validate-$name.log" 2>&1
  echo "validate $name $?" >> "$OUT/exit_codes.txt"
  rm -rf "$OUT/tables-$name"
done
```

Commit back: `out/every-version/` (logs, gate reports and exit codes only; the tables are deleted as it goes). The build logs list the row count of every table per folder.

### Job 4: final build, with the repo files that move to the live data

The same build as job 2, but with the committed state as the previous build (so `first_seen_version` and the row-count and changed-share gates compare with it), and writing the repo's own outputs in place: LATEST.json, samples/, data/state/ and the two battlecatsinfo check files. It stops before writing anything if a gate fails. The release zips it makes are the ones to hand to the sibling tools; LATEST.json records their hashes.

```sh
OUT=out/final
mkdir -p "$OUT"
set -e
uv run --frozen bc-dataset fetch --source forgejo --dest .cache/forgejo --select newest \
  > "$OUT/fetch.log" 2>&1
cp .cache/forgejo/fetch_manifest.json "$OUT/fetch_manifest.json"
uv run --frozen bc-dataset build --input .cache/forgejo --out "$OUT/tables" --state data/state \
  > "$OUT/build.log" 2>&1
uv run --frozen bc-dataset validate --out "$OUT/tables" --state data/state \
  --report "$OUT/gate_report.json" > "$OUT/validate.log" 2>&1
uv run --frozen bc-dataset release --out "$OUT/tables" --dist "$OUT/dist" --latest LATEST.json \
  > "$OUT/release.log" 2>&1
uv run --frozen bc-dataset samples --out "$OUT/tables" --samples samples \
  --summary "$OUT/row_counts.csv" > "$OUT/samples.log" 2>&1
uv run --frozen bc-dataset save-state --out "$OUT/tables" --state data/state \
  > "$OUT/save_state.log" 2>&1
git clone --quiet --filter=blob:none --no-checkout \
  https://github.com/battlecatsinfo/battlecatsinfo.github.io .cache/bci
git -C .cache/bci sparse-checkout set --no-cone /data/
git -C .cache/bci checkout --quiet 4baf8c1b468230a14f9350d646f60d888e3fe75d
uv run --frozen bc-dataset crosscheck --out "$OUT/tables" --battlecatsinfo .cache/bci/data \
  --input .cache/forgejo --write registry/checks/battlecatsinfo_crosscheck.yml \
  --write-stages registry/checks/battlecatsinfo_stage_crosscheck.yml > "$OUT/crosscheck.log" 2>&1
uv run --frozen bc-dataset golden --out "$OUT/tables" > "$OUT/golden.log" 2>&1
git status --porcelain > "$OUT/repo_status.txt"
git diff --binary > "$OUT/repo.patch"
```

Commit back: `out/final/` without `tables/` (logs, gate_report.json, row_counts.csv, fetch_manifest.json, dist/ with the zips and SHA256SUMS, repo_status.txt and repo.patch). `repo.patch` holds the changes to LATEST.json, samples/, data/state/ and registry/checks/; the maintainer applies it to the same commit, then runs `make claims` and `make verify` and commits. Nothing is published (BC_DATASET_PUBLISH stays unset).

## After the runs

- Read `survey.json` version by version: field counts per file show where columns were added (for example Map_option.csv going from 17 to 18 fields, t_unit.csv rows growing past 110 cells), header rows show renamed columns, and quirks show encoding or delimiter changes.
- To survey only folders added since the last survey, the survey job can pass `--min-version` to the fetch (the 2026-11-30 survey of Forgejo 2e46e56 used 15.7.1, so en, kr and tw 15.7.0 were not surveyed). The commands above are unchanged.
- Every parser change cites its source (BCU at a pinned commit, the file's own header row) in registry/columns.yml, as for every other column.
- The scheduled build workflow kept reading the GitHub copy until a live build had passed every gate. Job 4 did (bc-suite-wip run 43124596021, at 9d8aafd; bc-suite-wip is Andrew's private workspace repository, so its runs are not public; Forgejo 8644713), and job 3 on the same commit built and validated all 55 folders (run 43124610164). The repo then moved to the live data and the workflow switched to Forgejo: `bc-dataset upstream --source forgejo` (one `git ls-remote`, the same User-Agent, 403 or 429 stops with exit code 4), then `bc-dataset fetch --source forgejo --select newest` only when Forgejo moved (D-68). Publishing stays off.
