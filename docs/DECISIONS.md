# Decisions log

Entries marked "for Andrew" need his explicit choice before Stage 2. Each one names the conservative default that Stage 2 will follow if he gives no other instruction.

## Stage 1 (2026-10-19 to 2026-10-21)

**D-1. Verdict GO WITH CHANGES, not INCONCLUSIVE.** Three hosts were blocked: Forgejo, Codeberg and Miraheze. Even so, the GitHub copy of BCData and three independent column readings could be read and cross-checked. Neither NO-GO condition holds (see STAGE1_REPORT).

**D-2 (for Andrew). How to get current-version data.** Forgejo robots.txt appears to disallow raw files, archives, release downloads and the API for all user agents. This is a lead read through a summarizing tool. Default:
- Stage 2 builds against the GitHub copy (EN, KR and TW at 14.7.0; JP at 15.0.0) and labels it stale.
- The live Forgejo fetch is written but ships disabled (`workflow_dispatch` only, no schedule).
- It is enabled only after (a) a human reads robots.txt and (b) fieryhenry agrees, or names a preferred method such as `git clone`.
- No route around robots.txt is used.

**D-3 (for Andrew). Publishing derived tables when no upstream licence exists.** No licence was found for BCData or BCU. The facts belong to PONOS. Recommended default:
- Publish only derived factual tables: names and numbers, with sources and statuses.
- Never publish raw files or descriptions.
- Credit BCData. Keep the takedown statement.
- Tell fieryhenry before the first public release.
- Until Andrew says yes, Stage 2 builds releases only as local dry-run artifacts.

**D-4 (spec default, for Andrew to confirm). No unmapped raw numeric columns.** Columns with `unknown` status appear in the registry by index only, never in clean tables.

**D-5. Column sources.**
- The registry cites BCU (S2, no licence, read only) and nyanko `data/` (S2, Apache-2.0) for column meanings.
- The battlecatsinfo TSVs (MIT) serve as an independent numeric check.
- No code from any of them is copied.
- Their agreement makes a column `cross-checked` in docs.
- The registry status `confirmed` still waits for the spec's 10-unit and 10-enemy wiki sample check by a human.

**D-6 (for Andrew). `unit_id` = raw file number minus 1**, so `unit001.csv` is unit_id 0. This matches battlecatsinfo and the BCU internal index (S1/S2 agreement on 2,063 of 2,071 forms with this mapping). bcplanner uses 1-based keys, so the README will say plainly that we are 0-based. `enemy_id` = row index after the 2 header lines of `t_unit.csv`, per BCU and nyanko.

**D-7. Scope change: no attack frequency in v1.**
- It needs animation lengths, which BCData DataLocal does not contain.
- v1 publishes `foreswing_frames` and `time_between_attacks_frames`. Both are cross-checked.
- Attack frequency stays UNKNOWN (OQ-4).
- The core "attack timing" requirement in the NO-GO list is met by these two columns.

**D-8. Scope change: cost column.** It is published as `cost_eoc1_raw`, with a caveat that the cost shown in game varies by chapter (OQ-3). Nothing is called plain "cost" until a wiki check confirms it.

**D-9 (for Andrew). Name.**
- No collision was found for `bc-dataset`, `bc-tables` or `bc-opendata`. The checks were partial because GitHub search is unavailable here.
- `bc-dataset` is close to the upstream name "BCData", which could confuse players.
- Default: keep `bc-dataset` and put "interpreted tables, not raw files; see BCData for raw files" in the first README lines.
- Alternative: `bc-tables`.

**D-10 (for Andrew). Relationship to battlecatsinfo.**
- battlecatsinfo already publishes interpreted unit, enemy and stage TSVs for JP and TW under MIT, and it is maintained.
- Default: still build bc-dataset, narrowed to what battlecatsinfo lacks:
  - a documented column registry with sources and status
  - EN and KR coverage
  - per-version release assets with hashes and provenance
  - CSV and Parquet output
- Credit battlecatsinfo, and contact its maintainers before launch.
- Alternative: contribute a data dictionary and export to battlecatsinfo instead.

**D-11. Secondary tables.**
- `unit_form_abilities`, `stages` and `stage_spawns` stay in v1 only for columns that BCU and nyanko both map, with a passing wiki sample.
- Otherwise they are deferred, as the spec allows (ship fewer tables).
- `stage_spawns` is the most likely to slip (OQ-7, OQ-8).

**D-12. Inputs from siblings.** None, as the spec states. There are no differences to log.
