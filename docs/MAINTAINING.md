# Maintaining

How the shared machinery from bc-template works, and how to keep it working with almost no effort. The sections up to "Removing the template demo" come from the template and stay true in every repo. The last sections describe this repo's own pipeline.

## Make targets

| Target | What it does |
|---|---|
| `make verify` | `lint`, `test`, schema validation, data dictionary check, claims check, console examples, site offline check, social preview check. Must pass from a fresh clone. |
| `make lint` | `ruff check .` with the settings in pyproject.toml. |
| `make test` | `pytest`, then `node --test`. If node is missing it is skipped with a note, unless JavaScript tests exist, in which case it fails. |
| `make claims` | Rewrites every claim marker from its producer, then lists numbers outside claim markers (warnings only). |
| `make examples` | Runs every `console example` block in README.md and docs/. |
| `make dictionary` | Regenerates docs/DATA_DICTIONARY.md from the schemas. |
| `make social-preview` | Regenerates .github/social-preview.png from project.json. |
| `make ship-check` | The final gate. Fails on the untouched template by design. |

Python runs through `uv run --frozen`, so every command uses the versions pinned in uv.lock. `make verify PY=python3` uses another interpreter that already has the packages.

## Claims and caveats

A number in README.md or docs/ that comes from an output sits inside a claim marker, written as `<!-- claim:some-id -->42<!-- /claim -->`. A producer in `claims/*.py` returns the text, through a module-level `CLAIMS: dict[str, Callable[[], str]]`. `make claims` rewrites the markers; `make verify` fails, showing the expected and the found text, when a marker is stale. Markers inside code spans and code blocks are treated as examples and ignored, and docs/inputs/ is never scanned.

A caveat paragraph starts with `<!-- caveat:some-id -->`. Every ID in caveats.txt must appear exactly once in README.md or docs/, so deleting a caveat fails the build.

`python tools/claims.py --lint-numbers` lists numbers outside claim markers. It ignores versions, years, section and step numbers, numbered list items, headings, URLs and console examples. Treat each line it prints as a question: should this number come from an output?

## Console examples

A fenced block with the info string `console example` is run by `make examples`. Lines starting with `$ ` are commands, run through the shell from the repo root with a timeout (60 seconds unless `timeout=N` is given). The lines after a command are its expected output, stdout and stderr together. A line that is exactly `...` matches any number of lines. Every command must exit 0, except that `exit=N` in the info string sets the expected exit code of the last command in the block.

Example commands must not modify tracked files. In a git checkout the runner compares the working tree before and after and fails if a tracked file changed. Write scratch output to a temporary or ignored location.

## Schemas and the data dictionary

Every output has a JSON Schema (Draft 2020-12) in `schemas/` with a `schema_version` property. `schemas/MAP.yml` maps glob patterns of data files to schemas; `tools/validate_schemas.py` checks JSON, JSONL and YAML files and prints the file, the path inside it and the rule broken.

Every property needs `description`, `x-unit` (a string, or null when there is no unit) and `examples`. `tools/data_dictionary.py` writes docs/DATA_DICTIONARY.md from the schemas and lists every field that lacks one of these. `make verify` fails if the committed dictionary is stale; run `make dictionary` and commit.

## Outputs, fetching and failures

- Write outputs with `tools/stable_json.py` (`write_if_changed`, `write_jsonl_if_changed`). Keys are sorted, the format is fixed, and a file is only rewritten when its bytes change, so a workflow can commit only when output changed.
- Fetch with `tools/polite_http.py`. Create one `PoliteClient` per run. It sends a User-Agent with the repo URL, uses ETag and Last-Modified with a cache in `.cache/http/`, retries only network errors and 5xx with capped exponential backoff, stops at once on 403 or 429, and refuses a second fetch of the same URL in one run. `BC_OFFLINE=1` serves fixtures only.
- When a pipeline gate fails, keep the last good output and call `tools/gh_issue.py` with a stable failure key. It keeps exactly one issue per key, found by a hidden marker in the issue body: it updates the open one, reopens the newest closed one, or creates one. The workflow job needs `permissions: issues: write` and `GITHUB_TOKEN` in its environment. `--dry-run` makes no network calls.

## Static site

If the repo has a `site/` folder, `tools/site_offline_check.py` fails on any load from another origin in HTML, SVG, CSS or JS. Plain `<a href>` links are allowed. Namespace URIs that browsers never fetch go in tools/site_offline_allow.txt. Vendor third-party files into `site/` instead, and record their licence in NOTICE.

## Social preview

`make social-preview` draws the 1280x640 image from `repo_name`, `description` and `repo_url` in project.json, with flat shapes and Pillow's embedded Aileron font (licence in NOTICE). `make verify` fails when the committed image no longer matches project.json. Upload the image in the repo settings by hand; it is listed in docs/LAUNCH_CHECKLIST.md.

## Scheduled workflows and the keepalive

The rule, from the GitHub documentation source (repository github/docs at commit 497671ebee089b38c8dc13ee9d09422405556ef3, read through raw.githubusercontent.com on 2026-10-19):

- data/reusables/actions/scheduled-workflows-disabled.md: "In a public repository, scheduled workflows are automatically disabled when no repository activity has occurred in 60 days."
- content/actions/reference/workflows-and-actions/events-that-trigger-workflows.md, section `schedule`: scheduled workflows run only on the default branch, with `GITHUB_SHA` the last commit on the default branch and `GITHUB_REF` the default branch. The same page says a deactivated scheduled workflow is reactivated when a user with write permission commits a change to its `cron` schedule.
- data/reusables/actions/schedule-delay.md: scheduled runs can be delayed at busy times, including the start of every hour, so the cron minute here is 17.
- content/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows.md: how to re-enable a disabled workflow by hand (Actions tab, or `gh workflow enable`).

`.github/workflows/keepalive.yml` runs weekly. `tools/keepalive.py` checks the committer date of the newest commit and, only if it is more than 45 days old, rewrites `.github/keepalive.txt` and commits it as `github-actions[bot]`; the workflow then pushes. With a weekly run the commit lands between day 45 and day 52, before day 60. Do not change it to commit daily. Not stated in the pages above, and so unverified: that a push made with the workflow's GITHUB_TOKEN counts as "repository activity". This is in docs/FIRST_RUN_CHECKLIST.md.

## CI and when ship-check runs

`.github/workflows/ci.yml` runs `make verify` on every push and pull request. Its last step runs `make ship-check` only when the folder `template_demo/` does not exist. The step is a shell test (`if [ -d template_demo ]`), so the template and a repo still in M1 stay green, and from the moment M1 deletes the demo every push is held to the ship rules. Checkout uses `fetch-depth: 0` because ship-check reads every commit author.

## What ship-check enforces

Settings live in tools/ship_check.toml; change them only with a line in docs/DECISIONS.md.

- Placeholder words and leftover skeleton markers in any text file, except CLAUDE.md, docs/SPEC.md, tools/ship_check.py and tests/tools/. The word list is in tools/ship_check.py.
- Template leftovers: `template_demo/`, any other path with template_demo in its name, TEMPLATE_README.md, project.json still naming the template, and CITATION.cff whose title or repository-code does not match project.json.
- Em dashes and en dashes in docs: Markdown, text, CFF and HTML files, NOTICE and the issue forms.
- Image, audio, video and archive files, except `.github/social-preview.png`.
- Data files over 256 KB outside folders named fixtures, samples or data, except the exact paths in `allowed_large_files` (only registry/columns.yml, D-52).
- Loads from other origins in `site/`.
- Secret patterns (GitHub, AWS, Slack and Google keys, private keys, long quoted values assigned to names like api_key or password).
- Commit authors other than the noreply address in CLAUDE.md section 1 and the GitHub Actions bot.
- Workflow lines marked `# SHA UNVERIFIED`.

## Pinned actions

Each third-party action is pinned to a full commit SHA with the tag in a comment. They were checked on 2026-10-19 with `git ls-remote --tags` against the action's own repository (each tag is a lightweight tag that points straight at the commit), and the action.yml at each SHA was read to confirm the inputs used.

| Action | Tag | Commit |
|---|---|---|
| actions/checkout | v7.0.1 | 3d3c42e5aac5ba805825da76410c181273ba90b1 |
| actions/setup-python | v7.0.0 | 5fda3b95a4ea91299a34e894583c3862153e4b97 |
| astral-sh/setup-uv | v10.3.0 | 1c37ad07a6a961277cf70c0d37d6f313000f5884 |

To update one: run `git ls-remote --tags https://github.com/OWNER/ACTION`, take the commit for the new tag (for an annotated tag, the line ending in `^{}`), read its action.yml, and change the SHA and the comment together. If a SHA cannot be checked, mark the line `# SHA UNVERIFIED` and add it to docs/FIRST_RUN_CHECKLIST.md; ship-check will refuse to pass until it is checked.

## Dependencies and the lockfile

The lockfile is uv.lock, made with uv 0.11.32; CI installs the same uv version. The tools' packages are in the `tools` dependency group and pytest and ruff in `dev`; a tool's own runtime dependencies go in `[project] dependencies`. `exclude-newer` in pyproject.toml makes uv ignore releases newer than a fixed date, so a lock never picks up a package released days earlier. To refresh: move that date to about two weeks before today, run `uv lock --upgrade`, run `make verify`, and commit pyproject.toml and uv.lock together.

## Removing the template demo

In M1, once the repo has its first real schema, output, claim and console example, delete all of these, then run `make dictionary` and `make verify`:

- the folder `template_demo/`
- `schemas/template_demo_output.schema.json` and its line in `schemas/MAP.yml`
- `claims/template_demo.py`
- `docs/TEMPLATE_DEMO.md` and the `template-demo-synthetic` line in caveats.txt

`make verify` names anything left behind (a MAP.yml line pointing at a deleted schema, a caveat ID with no marker), and `make ship-check` names any leftover file.

## This repo's pipelines

### The build workflow (.github/workflows/build.yml)

- **Schedule:** once a day at 05:41 UTC, plus "Run workflow" by hand (inputs: `commit`, default HEAD; `force`; `fixtures`; `require_same_tables`, the launch check of D-72). bc-changes reads Forgejo once a day at 17:41 UTC, so the suite's scheduled reads total two a day, as fieryhenry was told (D-75). The job first checks for git 2.44 or later (D-74).
- **Fetch:** `bc-dataset upstream --source forgejo` runs one `git ls-remote` of https://git.battlecatsmodding.org/fieryhenry/BCData and compares HEAD, and the source repository, with LATEST.json. Only if it moved (or `force` is set) does `bc-dataset fetch --source forgejo --select newest` make one shallow, blobless git fetch and a sparse checkout of the parser's files in the newest version folder per region (D-58). The User-Agent names this repo; an HTTP 403 or 429 stops the run with exit code 4 and nothing is retried. The workflow read the GitHub copy until the live build passed every gate (D-68). Do not point it back at the GitHub copy: that copy stopped at 14.7.0, so `upstream` would report a change against LATEST.json's Forgejo commit, and the build of 14.7.0 would fail the version gate.
- **Build:** `bc-dataset build --input .cache/forgejo --out build/tables --state data/state`.
- **Gates:** `bc-dataset validate` (see the module docstring of src/bc_dataset/validate.py): schema, formats (CSV, Parquet and JSON equal), registry coverage, keys, text, row counts (90% to 150% of the last build), changed rows (at most 25%), version not going back, and agreement between regions on the same game version except registry/regional_differences.yml.
- **Failure keys:** `gate-<name>-<region>` (for example `gate-rowcount-en`), `gate-regions-<a>-<b>`, and `build:workflow` for anything outside the gates. One issue per key, labelled `pipeline-failure`, through tools/gh_issue.py. On failure nothing is committed or published.
- **Launch check (D-72):** with the `require_same_tables` input, `bc-dataset match-tables --out build/tables --reference data/handover` runs right after the gates and stops the run unless every table of every region has the game version, row count and CSV SHA-256 recorded in data/handover (the `_versions` tables of the four zips handed to the sibling tools; `_columns` and retrieval times are not compared). After the launch, data/handover is history; keep it, or delete it together with the input.
- **Package:** `bc-dataset release --out build/tables --dist dist --latest LATEST.json` writes `dist/<region>-<version>/bc-dataset-<region>-<version>.zip` and `SHA256SUMS`, and updates LATEST.json with `published: false`.
- **Publish:** only when the repository variable `BC_DATASET_PUBLISH` is `true` (D-3). It runs `gh release create` per region and version, never replaces an existing release, then rewrites LATEST.json with asset URLs.
- **Commit:** samples, state, LATEST.json and claim markers, as `github-actions[bot]`, only when something changed. `make verify` runs before the commit.

### Rerun by hand

The exact Actions commands for the survey, the live build and the final build job are in docs/LIVE_DATA.md. The commands below are what the build workflow runs. Forgejo is blocked from some sandboxes; run them in GitHub Actions if so.


```sh
bc-dataset upstream --source forgejo
bc-dataset fetch --source forgejo --select newest --dest .cache/forgejo
bc-dataset build --input .cache/forgejo --out build/tables --state data/state
bc-dataset validate --out build/tables --state data/state
bc-dataset release --out build/tables --dist dist --latest LATEST.json
bc-dataset samples --out build/tables --samples samples
bc-dataset save-state --out build/tables --state data/state
make claims
```

To check against battlecatsinfo after a build, with its `data/` folder at the pinned commit: `bc-dataset crosscheck --out build/tables --battlecatsinfo path/to/data --input .cache/forgejo --write registry/checks/battlecatsinfo_crosscheck.yml --write-stages registry/checks/battlecatsinfo_stage_crosscheck.yml`. `--input` (the fetched folder the build came from) adds `map_links`, the evidence for the family to map-number links in registry/stage_families.yml; `make verify` fails if the recorded links and the committed evidence disagree, so after a new game version, rerun it and update registry/stage_families.yml to what `map_links` finds (a link that no longer holds becomes null, and its family's star levels drop out). To check golden cases against a full build: `bc-dataset golden --out build/tables` (it prints how many cases passed, failed or wait for a build of their own region and game version).

To run the release path on the SYNTHETIC fixtures in Actions, start the build workflow by hand with the `fixtures` input set; it builds, validates and packages the fixtures and stops, with read-only permissions. Locally, `make fixtures-run` does the same.

**Planned: a changed-share gate for the stage tables (D-42, OQ-22).** Today the changed-share gate covers only units, unit_form_stats and enemy_stats (D-40), so a registry error in a stage column passes every gate on real data (audit 2, A2-m4). Once data/state holds two game versions of history for a region: add `stages` (key `stage_id`) and `stage_spawns` (key `stage_id`, `line_index`) to `FINGERPRINT_TABLES` in src/bc_dataset/state.py, look at the changed share between the two versions, set a threshold for each table in src/bc_dataset/validate.py from what was seen, record it in docs/DECISIONS.md, and add a test that a swapped pair of stage columns trips it. Until then, rerun `bc-dataset crosscheck --write-stages` after any registry change to a stage column and compare the result with the committed file.

When a change adds rows on purpose (a new table, or a new entity type in `names`), the row-count gate fails against the previous state. Validate that one build without `--state`, check the new counts by hand, then run `save-state` so the next build compares against them (this is what D-32 records for the stage names).

### Changing the registry

Labels follow one recorded rule: `verification_rule.independent_sources` at the top of registry/columns.yml lists the sources that count toward `cross-checked` (now `bcu` only; nyanko does not count, D-29, and battlecatsinfo is listed under `consistency_checks`, compared but not counted, D-53). `registry.load()` refuses an entry labelled higher than its sources allow. Editing that list changes what every label may be; then fix the labels the loader names and rerun `make claims`. The same rule sets `independence_unproven` (D-41): it is true for a cross-checked entry until a source listed under `verification_rule.independence_confirmed` backs it or the column becomes `confirmed`; the loader names any entry whose value disagrees.

1. Edit `registry/columns.yml` (every entry needs a source with the line it quotes).
2. `make registry-schemas` regenerates `schemas/table_*.schema.json`; `make dictionary` regenerates docs/DATA_DICTIONARY.md. `make verify` fails while either is stale.
3. Rebuild, then commit the registry, schemas, dictionary, samples, state and LATEST.json together. LATEST.json's hashes change whenever the zip contents change, including the registry and dictionary copies inside it.

### Map_option.csv layout (D-45, D-63)

Map_option.csv is read by its header row (`rawio.map_option`). `rawio.MAP_OPTION_HEADERS` lists the five layouts seen from 14.7.0 to jp 16.0.3 (17 cells up to 15.0.x, then 18, 19 and 20 cells, and 21 cells in jp 16.0.x, D-77); the star count and stars are found by their header names, `星解放` and `星1倍率` to `星4倍率`. A header not in that list, or a line with a different number of cells from its header, stops the build (audit 3 A3-M2). When that happens: read the new header (run `bc-dataset survey`, docs/LIVE_DATA.md), check where the named cells are and that BCU at its newest commit reads them the same way, add the header to the list with a comment saying where it was seen, add a fixture test, and rebuild. The registry's raw_index for these columns stays the 17-cell layout's cell, and `raw_index_by_layout` gives the cell in every known layout; add the new layout there too (a test checks both against the headers). Each build's `_columns` table gives the cell of the layout it read, with the header name in `raw_header` (D-69). A new cell whose meaning no source gives is not read: name it in the file's `not_published` reason and add an open question, as for `上限拡張指定` (OQ-35, D-77).

StageName files are read by position up to each line's end marker (`＠`); fields after it are ignored, so their number changing between versions is not a layout change. A file with more end markers than non-blank lines stops the build (exit code 2, D-77): some line holds two maps or a new column. When that happens, run the survey, read how the lines are laid out, and change `rawio.stage_names` with a fixture test before rebuilding.

Stage_option.csv and Charagroup.csv are read by fixed raw_index, and each column read from them names its cell in `raw_header`. `build.header_cells` checks every such name against the file's first line before a build; if a name is missing or has moved, the build stops with exit code 2 and names the file and the cell (D-69). Treat it like a new Map_option.csv layout: read the new header, re-check the cited BCU lines, then update raw_index and raw_header together.

### When upstream changes format

The build stops with exit code 2 and a plain message when a raw file has an unexpected shape (blank lines inside data, non-integer cells, missing files, gaps in unit file numbers). Read the cited BCU and nyanko lines again at their newest commits, update the registry with new pins, and rebuild.

### When a new region version appears with new regional differences

The `regions` gate fails. Check whether the difference is real (wiki or game), then add it to registry/regional_differences.yml with a note in the commit message. The other way round, `bc-dataset validate` prints a warning (not a failure) for a listed difference that no longer occurs between two regions it compared; remove that entry and update the file's note, so the difference cannot come back unnoticed (D-70).
