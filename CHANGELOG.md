# Changelog

All notable changes to this repo are listed here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and versions
follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).
Breaking changes to outputs or schemas happen only in major versions.

## [Unreleased]

### Added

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
