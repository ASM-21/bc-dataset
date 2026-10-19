# SPEC: bc-dataset

Repo name: `bc-dataset`. Alternates if there is a name collision: `bc-tables`, `bc-opendata`.
Repo description (apply later): "Clean, documented Battle Cats data tables (units, enemies, stages) as CSV, Parquet and JSON for EN, JP, KR and TW. Every column explained and sourced."
Extra topics: `dataset`, `csv`, `parquet`, `game-data`, `data-dictionary`.

Read the sections "Stage 1 stop conditions" and "Inputs from sibling repos" at the end of this file before starting Stage 1. This file is saved as docs/SPEC.md in the repo.

## 1. What this is and who it is for

The suite's data hub. It converts public game data into tidy, documented, validated tables, so that spreadsheet users, analysts, bot authors and the other suite tools can work with Battle Cats data without reverse-engineering numeric columns. Audiences: people who open CSVs in Excel or Sheets; analysts using pandas or DuckDB; developers of calculators, bots and sites; researchers.

How it differs from BCData (fieryhenry): BCData publishes raw decrypted game files per version. bc-dataset publishes interpreted tables with column names, units, types, sources and a verification status for every column. State this difference near the top of the README, and credit BCData.

## 2. Why it is worth building (October 2026 research; confirm in Stage 1)

- Raw files are numeric tables whose column meaning lives in people's heads and in tool source code. Scrapers of My Gamatoto and wiki HTML exist because people want structured data.
- The community's pipeline from game update to raw data is fast (BCData on Forgejo received "jp 15.6.0 data" one day after the JP 15.6 release, per research). Nobody publishes the interpreted layer under a documented schema with provenance.

## 3. Upstream facts to verify in Stage 1

- BCData: Forgejo at git.battlecatsmodding.org/fieryhenry/BCData (current), Codeberg, and an archived GitHub copy (archived June 2026, so older). Record: how versions and regions are laid out (branches, tags, commits, folders), file names, encodings, and license status (research found none; record "unverified").
- Column semantics: read Battle Cats Ultimate source (battlecatsultimate org on GitHub: BCU-java-PC, BCU_java_util_common) for how files are parsed, and use the Miraheze wiki unit and enemy pages as an independent check. Do not copy BCU code (license unverified); learn the formats and write your own.
- If BCData is not reachable from your sandbox, develop against the GitHub mirror and small hand-built fixtures (A5), and design the pipeline so the first live run happens in Actions.

## 4. v1 scope (build exactly this; ship fewer tables rather than lower quality)

Tables, per region and per game version:
- `units` (one row per unit), `unit_forms` (one row per unit and form), `unit_form_stats` (base stats and level-curve parameters per form), `unit_form_abilities` (one row per form and ability, with parameters, normalized), `enemies`, `enemy_stats`, `stages` (map, stage, base data, restrictions if verified), `stage_spawns` (enemy, magnification, timing, count, boss flag as verified), `names` (localized names per region, names only).
- Metadata tables: `_columns` (the registry, section 5) and `_versions` (what version and commit each table was built from).
Later (v1.1, not now): talents, combos, treasure effects, drop tables, banner contents.

## 5. The column registry (the heart of the repo)

`registry/columns.yml`, one entry per raw column used: `table`, `raw_file`, `raw_index`, `name`, `dtype`, `unit` (frames, seconds, cost, percent, none), `meaning` (one sentence in your own words), `higher_is_better` (true, false, neutral, unknown), `sources` (list of: URL or path, commit, what it showed), `status` (`confirmed` = at least two independent sources agree, `single-source`, `unknown`), `notes`.
- Only `confirmed` and `single-source` columns appear in the clean tables, and the data dictionary shows each column's status. `unknown` columns are listed in the registry by index only. Default policy: do NOT publish unmapped raw numeric columns (legal exposure, CLAUDE.md section 3). Log this default in docs/DECISIONS.md as a decision for Andrew.
- To reach `confirmed`: two sources must agree, and a sample check must pass: for at least 10 sampled units and 10 sampled enemies, the clean value equals what the wiki shows. Record the sample and result in `registry/checks/`. Because your sandbox may not reach the wiki, write the check as a human step in docs/HUMAN_VERIFICATION.md and mark the column `single-source` until the result is recorded.
- Registry contributions: add an issue form "Propose a column meaning" requiring evidence (a source path or an in-game comparison).

## 6. IDs and keys

Document in docs/ID_SCHEME.md and enforce by tests: `unit_id` integer, `form` integer index with documented names (check how many forms exist and what they are called from sources), `enemy_id`, `stage_id` as a documented composite of map and stage. IDs never change across versions or regions. Regional differences are expressed with a `region` column and `first_seen_version` per region, never by changing IDs. Primary keys unique; foreign keys valid.

## 7. Distribution (nothing to host)

- GitHub Releases, one per region and game version, tag `en-15.6.0` style, with `bc-dataset-<region>-<version>.zip` (CSV and Parquet for every table, plus the registry slice and data dictionary) and `SHA256SUMS`.
- A committed `LATEST.json` with the latest release per region, asset URLs and hashes.
- The repo itself stays small: schemas, registry, pipeline, docs, fixtures, `samples/` (first 20 rows of each table from real data, so people can see the shape without downloading), and `examples/`.
- Optional single-file helper `bcds.py` (under 100 lines, standard library plus pandas optional): `load("units", region="en")` downloads from the release, verifies the hash and caches. Plus copy-paste examples for pandas, DuckDB, Excel and Google Sheets import, and plain SQL.

## 8. Pipeline

Workflow (every 12 hours plus manual): detect a new upstream data version, build all tables, validate, create the release, update `LATEST.json`, commit. Fail closed with an issue. Deterministic: identical input gives byte-identical outputs (sorted rows, fixed dtypes, fixed float formatting).

Validation gates: JSON Schema or Table Schema validation per table; primary and foreign key checks; per-column value-range checks (documented, from observed distributions plus sources, never invented); row-count regression against the previous version (flag large swings); cross-region consistency (shared IDs agree on shared attributes unless a documented regional difference exists); no free-text blobs beyond names.

## 9. Docs to write

README (the order in CLAUDE.md section 5; first example is a three-line pandas snippet and a three-line DuckDB snippet whose output is produced by `make claims`), docs/DATA_DICTIONARY.md (auto-generated from the registry, with status badges), docs/ID_SCHEME.md, docs/HOW_COLUMNS_WERE_CONFIRMED.md, docs/FAQ.md (includes "how is this different from BCData", "why are some columns missing", "why no images or descriptions"), docs/MAINTAINING.md.

## 10. Accuracy plan specific to this tool

Adversarial audit items below are run in Stage 3 by a fresh session. Stage 2 runs only the 5-record self-check from CLAUDE.md section 9.

- Statuses: every column; every table's completeness claim ("all units present in this version", with how that was checked).
- Tests: schema, keys, ranges, determinism, release-asset hash verification, round-trip (CSV and Parquet equal), registry coverage (every column in a clean table has a registry entry with at least one source), no unmapped column leaks.
- Human verification items: sample comparisons against the wiki for each table; one in-game comparison per ability type; confirmation of form names and counts.
- Adversarial audit: pick 20 random rows, trace each value from raw file to clean table by hand; deliberately mislabel one column in a copy of the registry and show that a test catches it (for example via a sampled comparison against fixtures); list every column whose meaning rests on a single source.

## 11. Repo layout

`src/bc_dataset/` (fetch, parse, build, validate, release), `registry/columns.yml`, `registry/checks/`, `schemas/`, `samples/`, `examples/`, `fixtures/`, `tests/`, `docs/`, `LATEST.json`, `.github/workflows/{build.yml, ci.yml, keepalive.yml}`.

## 12. Acceptance criteria

1. `make verify` passes from a fresh clone using fixtures only.
2. Every column in every clean table has a registry entry with sources and a status, and the data dictionary is generated from it.
3. No raw unmapped numeric columns are published.
4. Output is deterministic and hash-verified.
5. The release workflow runs against fixtures in a dry-run mode and produces the expected assets locally.
6. Every README number is produced by `make claims`.
7. The final report lists, per column group, how many columns are confirmed, single-source and unknown.

Stretch (after all of the above): talents and combos tables; a Table Schema (frictionless) descriptor for each table.

## Stage 1 stop conditions

NO-GO if any of these holds after you have actually tried:
- No copy of the decrypted game data can be retrieved for at least one region and one recent version from any source the spec names.
- The core columns cannot reach at least `single-source` status: for cat forms, HP, attack power, attack timing, cost, range and speed; for enemies, HP, attack power and range. Without them the tables are not useful.

GO WITH CHANGES if:
- Some secondary tables (abilities, spawns) cannot be sourced: ship fewer tables, as the scope already allows.
- An existing project already publishes interpreted, documented tables for part of the scope (check the leads in docs/inputs/RECON_SEEDS.md): scope this tool to what it lacks, and credit it.

Always report the licence and terms evidence for BCData and every other upstream, including "none found", and ask Andrew to decide explicitly whether to publish derived tables without a confirmed upstream licence. Recommend a default.

## Inputs from sibling repos

None. This repo is the source of the canonical IDs and column registry. When finished, its docs/ID_SCHEME.md, registry/columns.yml, docs/DATA_DICTIONARY.md, samples/, LATEST.json and docs/RECON.md are what the other tools take as inputs.
