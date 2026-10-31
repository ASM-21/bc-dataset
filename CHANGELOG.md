# Changelog

All notable changes to this repo are listed here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and versions
follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).
Breaking changes to outputs or schemas happen only in major versions.

## [Unreleased]

### Added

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
