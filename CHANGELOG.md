# Changelog

All notable changes to this repo are listed here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and versions
follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).
Breaking changes to outputs or schemas happen only in major versions.

## [Unreleased]

### Fixed

- Docs said the battlecatsinfo consistency figures were measured on EN 16.0.0 and
  JP 16.1.0; they were measured on EN, KR and TW 15.6.1 and JP 15.7.2, and now
  say so through new claims `xcheck-version-<region>` and
  `stagecheck-version-<region>`. docs/FAQ.md said Voli has 3 forms in EN
  16.0.0 (the tables hold 4), and docs/HUMAN_VERIFICATION.md said the form
  count cases were re-read on 16.0.0. A new test,
  tests/test_claim_versions.py, keeps check figures and current versions
  apart (D-82).
- README, the `bcds.py` docstring and the note in LATEST.json no longer say
  releases are unpublished; eight releases are out and `bcds.load()` downloads
  them.

### Added

- `units.rarity_label`: an English label for each rarity code, the same in
  every region (Normal, Special, Rare, Super Rare, Uber Super Rare, Legend
  Rare; empty for any other code). Table schema 1.5.0, additive. The label is
  left out of the state fingerprints, so the first build with it compares
  cleanly with the saved state (D-81).

### Fixed

- The launch run of 2026-12-14 (build run 49314232698) published the four
  releases (en-15.6.1, jp-15.7.2, kr-15.6.1, tw-15.6.1) and then failed before
  its commit, because two tests still required LATEST.json to say nothing was
  published. Both tests now hold before and after the launch. LATEST.json now
  lists the four releases as published, with each asset's sha256 read from the
  published zip (a rebuild would change it, since the zip holds its retrieval
  time), and the `_versions` samples carry the release's retrieval time.
  data/state is unchanged: it already held 15.6.1 and 15.7.2 at Forgejo
  8644713.

### Added

- While publishing is off, a build keeps its dry-run zips as a private
  7-day workflow artifact for the sibling tools (D-79).
- Until the first release exists, only the launch run commits samples, state
  and LATEST.json; a scheduled run builds and validates the newest version and
  then stops, so the launch run can still build the handed-over commit (D-78).
- jp 16.0.x (BCData on Forgejo 2e46e56): Map_option.csv's 21-cell layout is
  read; its new cell `上限拡張指定` is UNKNOWN, not read and not published
  (OQ-35). The registry's `raw_index_by_layout` gains the 21-cell cells
  (only the registry schema's description changed; no table schema did). Any other
  layout still stops the build (D-77).
- A StageName file with more end markers than lines stops the build (exit
  code 2); empty fields after a line's end marker, which en, kr and tw
  StageName_RND and StageName_RR dropped at 2e46e56, change nothing (D-77).
- `bc-dataset match-tables` and the build workflow input `require_same_tables`:
  the launch run publishes only if every table equals the handed-over zips'
  tables, recorded in data/handover (D-72).
- Live data (D-57 to D-59, D-63, D-64): `bc-dataset fetch --source forgejo`
  reads BCData on fieryhenry's Forgejo by git only (one shallow, blobless fetch
  and a sparse checkout of the parser's files; 403 or 429 exits 4);
  `bc-dataset survey` describes the structure of every raw file the parser
  reads, without values (schemas/survey.schema.json); `bc-dataset build
  --folder` builds one folder of a many-version input. Commands for GitHub
  Actions: docs/LIVE_DATA.md.
- Map_option.csv is read by its header row; the four layouts seen from 14.7.0
  to 15.7.2 are known, and any other stops the build (D-63).
- registry/checks/wiki_form_counts.csv, wiki_stage_restrictions.csv and
  wiki_enemy_abilities.csv: wiki evidence of 2026-11-09 and 2026-11-11.

### Changed

- build.yml (audit 5): until a first release exists, only a run with
  `require_same_tables` publishes, even with BC_DATASET_PUBLISH set, so the
  first public release always passes the launch check (D-72); the git version
  check also stops on a version line it cannot read (D-74). Tested in
  tests/test_build_workflow.py.
- Wiki readings of 2026-11-26 (D-76): jp unit 740 (Trash Cat) is
  English-exclusive, as the placeholder rule assumed; Heracrist's en, kr and tw
  rows in registry/checks/wiki_form_counts.csv become `template match` (the
  wiki's description tabs show the True Form for JP only). No table changes.
- `_columns` gains `raw_header`, and its `raw_index` is the cell in the file
  each build read (D-69, audit 4 A4-m6; table schema 1.4.0, registry schema
  1.4.0, additive). The star columns of `stage_maps` now say cell 3 to 6 for
  15.1.0 and later (cell 2 to 5 in the 17-cell layout) with their header
  names. A Stage_option.csv or Charagroup.csv header whose named cell moved
  stops the build.
- `respawn_min_frames` and `respawn_max_frames` notes: BCU waits for the
  first cell when it is not below the second (OQ-34, D-73). Data unchanged.
- The build workflow runs once a day at 05:41 UTC, so that the suite's
  scheduled reads of Forgejo total two a day (D-75), and stops if git is
  older than 2.44 (D-74).
- D-61 is settled: Andrew kept the default on 2026-11-19 (placeholder units
  stay out, IDs reserved; D-71). No table changes.
- registry/regional_differences.yml: the 10 `max_plus_level` entries that
  the 15.6.1 data no longer has are removed, and `bc-dataset validate` warns
  about a listed difference that no longer occurs (D-70, audit 4 A4-m7).
- The repo moves to the live data (D-68): samples/, data/state/, LATEST.json
  and the battlecatsinfo check files come from the final live build (BCData on
  Forgejo at 8644713: en, kr and tw 15.6.1, jp 15.7.2; still unpublished), and
  every claim in README and docs follows it. The scheduled build workflow asks
  Forgejo (`bc-dataset upstream --source forgejo`, new option) and fetches the
  newest version per region from it. registry/checks/wiki_form_counts.csv
  gains the live versions; Heracrist stays open.
- `units.form_count` comes from nyankoPictureBookData.csv (D-60): units whose
  only third-form evidence was a name (en 714, jp 202, kr 635 and 648, tw 77
  and 622) and three unnamed units now list fewer forms.
- Unit files that copy the Cat's values and have no name in the region are left
  out (D-61): 155, 788 (en, tw, jp), 497 to 500 and 741 to 745 (jp).
- Credit for BCData in fieryhenry's words in README, NOTICE and each release
  README (D-57). Registry schema 1.3.0 (sources `bcsfe`, `bcdata_forgejo`).
- Table schema 1.3.3 (descriptions only): form_count, base_hp_trigger,
  first_spawn_frames and star_code meanings.

### Added (earlier, unreleased)

- Second increment (table schema 1.3.0, additive; decisions D-43 to D-51):
  tables `stage_families` (battlecatsinfo's labels per stage family),
  `stage_maps` (star levels and the enemy magnification at each, per map),
  `stage_restrictions` (Stage_option.csv rules per stage), `unit_groups` and
  `unit_group_members` (Charagroup.csv allow and deny lists) and
  `enemy_abilities` (26 abilities and 9 immunities), and the column
  `enemies.star_code`. Existing columns, IDs and rows are unchanged.
- registry/stage_families.yml (schema 1.0.0): the link from each stage family to
  the game's map numbers, where it holds (9 of 18 families), and the labels.
- `bc-dataset crosscheck --input <fetch>`: map-number link evidence
  (`map_links`); the cross-check now also compares enemy abilities, star codes,
  star levels, stage restrictions and unit groups with battlecatsinfo.
- State summary schema 1.2.0: `stage_option_rules` counts the Stage_option.csv
  rules that are published and those of unlinked collections.
- Transforms `zero_null` and `star_level` in the registry.

- `independence_unproven` (boolean) on every column and ability in
  registry/columns.yml, and two new `_columns` fields, `independence_unproven`
  and `verification_shown`. Every entry that BCU and battlecatsinfo agree on is
  shown as `cross-checked*` until their independence is shown (decision D-41).
  `verification` keeps the four CLAUDE.md A3 values. Table schema version
  1.2.0 (additive).
- Tables `stages` and `stage_spawns` for the 18 map-based stage families, with
  `stage_id` = `<family>-<map>-<stage>` from the stage file name, and stage
  names in `names` (new nullable column `stage_id`, entity type `stage`).
  Table schema version 1.1.0 (additive; existing columns and IDs unchanged).
- Stage cross-check against battlecatsinfo's `stage.tsv`
  (`bc-dataset crosscheck --write-stages`,
  registry/checks/battlecatsinfo_stage_crosscheck.yml) and a stage wiki check
  sheet (registry/checks/wiki_sample_stages.csv).
- `verification_rule` in registry/columns.yml: the one list of sources that
  count toward `cross-checked`; the registry loader refuses higher labels.
- A fixtures dry-run job in the build workflow (`fixtures` input).

### Fixed

- Stage files with a three-digit stage number (`stageL000_100.csv` to
  `stageL000_112.csv`, 13 stages and 103 spawn lines per region) were left out of
  `stages` and `stage_spawns`; they are now read, and a stage file of a published
  family whose name does not fit the pattern fails the build (Stage 3 audit 2,
  A2-M1). The `stage_id` pattern allows a stage number of 2 or more digits.

### Changed

- The wiki sample (HUMAN_VERIFICATION steps 1, 2 and 4, done 2026-11-06) is
  recorded in registry/checks/wiki_sample_*.csv and counts as a second source
  (`wiki_sample`, registry schema 1.2.0): 9 `unit_form_stats`, 7 `enemy_stats`
  and 4 `stage_spawns` columns are now `cross-checked*` (decisions D-54, D-55).
  Registry status stays `single-source`.
- `time_between_attacks_frames` (cats and enemies): the meaning now says it is
  raw x2 as BCU counts it, and that the wiki's attack cooldown is this value
  minus 1 (D-56). Values unchanged. Table schema 1.3.2 (descriptions only).

- Every column and ability that rested on BCU plus battlecatsinfo (108 entries) is
  now `single-source`, with `independence_unproven` false (decision D-53).
  battlecatsinfo's main developer said most of its formulas were referenced
  from Battle Cats Ultimate (https://github.com/battlecatsinfo/battlecatsinfo.github.io/issues/50), so its
  agreement is no longer counted as a second source. The value comparison stays
  as a consistency check: `verification_rule.consistency_checks` in
  registry/columns.yml (registry schema 1.1.0, additive). Table schema 1.3.1:
  only the label text in column descriptions changed.

- nyanko no longer counts as an independent source (decision D-29). Items whose
  only second reading was nyanko are now `single-source`.
- `bc-dataset golden` prints a note when there are no cases and a summary of
  passed, failed and waiting cases.
- Raw format errors name the raw file.

- Column registry `registry/columns.yml`: every published column with its raw
  file, raw index, transform, unit, meaning, sources (BCU and nyanko lines at
  pinned commits) and two labels (status and verification); the abilities
  list; raw indices that are not published.
- Tables `units`, `unit_forms`, `unit_form_stats`, `unit_form_abilities`,
  `enemies`, `enemy_stats` and `names`, plus `_columns` and `_versions`, as CSV,
  Parquet and JSON, schema version 1.0.0.
- Pipeline `bc-dataset` (fetch from the BCData GitHub copy, build, validate
  gates, release packaging in dry-run mode, samples, state, cross-check with
  battlecatsinfo, golden cases).
- Build workflow that fails closed, with publishing off by default.
- `bcds.py` helper, examples for pandas, DuckDB and SQL.
- Docs: ID scheme, accuracy, how columns were confirmed, FAQ, human
  verification steps and check sheets, first run and launch checklists.
- Issue form "Propose a column meaning".
- Shared tools from bc-template (claims, examples, schema validation, data
  dictionary, ship check and others).
