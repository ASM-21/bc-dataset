# Decisions log

Entries marked "for Andrew" need his explicit choice before Stage 2. Each one names the conservative default that Stage 2 will follow if he gives no other instruction.

## Stage 1 (2026-10-19 to 2026-10-21)

**D-1. Verdict GO WITH CHANGES, not INCONCLUSIVE.** Three hosts were blocked: Forgejo, Codeberg and Miraheze. Even so, the GitHub copy of BCData and three independent column readings could be read and cross-checked. Neither NO-GO condition holds (see STAGE1_REPORT).

**D-2 (for Andrew). How to get current-version data.** Stage 1 read Forgejo's robots.txt only through a summarizing tool, and the lead said it barred automated pulls. Update, 2026-10-23: the exact file was fetched from GitHub Actions on 2026-10-22 (see D-38 and docs/RECON.md section 3b). It is Forgejo's default robots.txt. For all user agents it disallows the web paths for the API, source views, raw files, commits, tags, branches, archives and release downloads; it does not list git's smart-HTTP clone and fetch paths. So the lead was too broad: robots.txt bars those web paths, not a git fetch. Default (unchanged):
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

## Stage 2 (2026-10-21 to 2026-10-22)

**D-13. Andrew's decisions on the Stage 1 report (2026-10-21).** All six recommended defaults are accepted:
1. D-2: build from the BCData GitHub copy; the live Forgejo fetch ships disabled; Andrew asks fieryhenry before it is enabled.
2. D-3: publish derived names and numbers only, with credit and the takedown notice. Releases stay in dry-run mode until Andrew confirms, after he has told fieryhenry.
3. D-4: never publish unmapped columns.
4. D-10: build bc-dataset narrowed to the column registry, EN and KR coverage, versioned releases and provenance; credit battlecatsinfo.
5. D-6: 0-based `unit_id` (file number minus 1).
6. D-9: keep the name bc-dataset.
Also accepted: bc-calc's request for a per-form attack animation length, only if it can be sourced (see D-22).

**D-14. `stages` and `stage_spawns` are deferred.** (Superseded by D-32 on 2026-10-23.) The `stage_id` composition (OQ-7) and the spawn line quirks (OQ-8) are not settled from two sources. `stage_id` is a suite contract that other tools will join on, so a guessed scheme would be worse than none. The spec allows shipping fewer tables. Listed in ROADMAP.md.

**D-15. Level curve lives in `units`, not `unit_form_stats`.** unitlevel.csv has one row per unit, not per form (BCU and nyanko both key it by unit). Copying it to every form would allow forms of one unit to disagree. It is published as 20 columns `growth_pct_lv001_010` to `growth_pct_lv191_200`.

**D-16. Two status fields per column.** The registry keeps the spec's `status` (confirmed or single-source; confirmed needs the wiki sample check) and adds `verification`, the suite label from CLAUDE.md A3 (cross-checked when two independent sources agree). So a column read the same way by BCU and nyanko and matching battlecatsinfo is `single-source` in status until the wiki check is recorded, and `cross-checked` in verification. Both appear in the data dictionary.

**D-17. Abilities (applies D-11).** An ability is published only when BCU and nyanko read the same raw index the same way. Each ability carries its presence rule and parameter indices in the registry. Not published, because only one source maps them or the meaning differs: cat warp (BCU does not read it for cats), conjure, recharge cut, drain immunity, the multi-band long-distance fields, per-hit ability masks, and target flags at indices 54 (witch) and 76 (eva). Enemy abilities are not a v1 table. No ability has a wiki sample yet, so all are `single-source` in status, like the core columns.

**D-18. Form count rule (superseded by D-60).** Raw unit files usually have 3 rows whether or not a unit has a true form (Stage 1, OQ-5). Rule (docs/ID_SCHEME.md): rows 0 and 1 are listed when present; row 2 when unitbuy shows true form evidence (index 23 non-zero, 25 or 20 not -1) or the region's name file has a real third name; row 3 likewise with ultra form evidence (24 non-zero or 26 not -1). It agrees with battlecatsinfo's form counts on <!-- claim:formcount-agree-en -->867 of 874<!-- /claim --> EN units. Disagreements are listed in registry/checks/battlecatsinfo_crosscheck.yml; most look like forms added after 14.7.0. It is a derived rule, labelled single-source.

**D-19. Names.** Only each region's main language is used (en, ja, ko, tw files). The extra EN-build languages (de, es, fr, it, th) are left for later. A name is dropped when it is empty, digit-only, a placeholder, the same as the previous form's name, or a shifted description, and invisible variation selectors are removed. The repeated-name rule is stricter than nyanko's: nyanko drops a repeated name only when the descriptions also match, this rule drops it whenever the name equals the previous form's (audit m2; kept by Andrew, D-31).

**D-20. `first_seen_version` comes from this dataset's own build history** (data/state/), not from the game. The history starts at the first build, so every ID in the first build shows that build's version. The column description says so.

**D-21. Rarity is published as `rarity_code` only.** Both sources read index 13 of unitbuy.csv as rarity, but neither gives English names for the codes. battlecatsinfo's units_scheme.json lists six Chinese labels in code order; that list is quoted in docs/ID_SCHEME.md as single-source, and no English label is invented.

**D-22. No attack animation length (bc-calc's request).** The BCData GitHub copy has no .maanim files (checked again in Stage 2: none of the files at ce139aac matches maanim, mamodel or imgcut). battlecatsinfo's catstat.tsv has `backswing` and `attack_frequency` columns, but its extractor is not public, so their method is unsourced. Not published; recorded as OQ-15 and in ROADMAP.md.

**D-23. Release zips are stored without compression.** Deflate output can differ between zlib builds, which would break the promise that the same build gives the same bytes. Parquet files inside are already zstd-compressed by the pinned pyarrow.

**D-24. Regional differences gate.** Regions on the same game version must agree on shared keys, except the entries in registry/regional_differences.yml. The current list holds every difference observed between en, kr and tw 14.7.0 in the mirror (plus caps, form counts from regional names, and unit_id 788). They are listed so the gate can pass, not because they are explained (OQ-17, OQ-18).

**D-25. Gate thresholds.** Row counts may move between 90% and 150% of the previous build; at most 25% of previous rows in units, unit_form_stats and enemy_stats may change. These are first guesses for a game that adds units each version and balances a few; they are in src/bc_dataset/validate.py and may need tuning after real updates (FIRST_RUN_CHECKLIST).

**D-26. Dependencies.** Runtime: pyarrow (Parquet), PyYAML and jsonschema. pandas and DuckDB are in the dev group only, to run the README examples. bcds.py needs only the standard library.

**D-27. Retrieval time of the committed build.** The mirror was cloned in this sandbox at 2026-10-22T00:33:32Z (the clone's .git/HEAD time); that value is in fetch_manifest.json and so in `_versions.retrieved_utc` and PROVENANCE.json. Update (Stage 3 audit 2, 2026-10-30): the outputs were rebuilt for fix A2-M1 from a new clone of the same commit, retrieved at 2026-10-30T21:02:13Z, which is now the value in `_versions` and LATEST.json's hashes.

**D-28. Fixtures are synthetic.** No raw game rows are committed, not even small excerpts, because BCData has no licence and CLAUDE.md section 3 forbids raw files. `make verify` runs on fixtures/SYNTHETIC_bcdata. Real-data checks use the committed derived outputs (samples/, data/state/, LATEST.json, registry/checks/).

## Stage 2 increment (2026-10-23)

**D-29. nyanko does not count as an independent source (Andrew, 2026-10-23; audit finding M3).** Checked again in this increment: nyanko's `data/docs/GRAPHICS.md` line 3 says "`engine.rs` was derived from the game", and `data/src/graphics/tools/crash.rs` line 19 says "Only the states the decompilation settles are reported" (Battle-Cats-Complete at 9597acbc). CLAUDE.md section 3 bars decompilations as a source. So:
- The rule is recorded once, as `verification_rule.independent_sources` in registry/columns.yml: `bcu` and `battlecatsinfo_xcheck`, at least two needed. `registry.load()` refuses any label above what that list allows, and tests/test_registry.py recomputes every label.
- Items whose only second reading was nyanko are now `single-source`. Items that also have battlecatsinfo's value-by-value agreement keep `cross-checked`. Independence note: battlecatsinfo (MIT) publishes tables made by its own extractor, which is not public; its agreement shows the same raw index read with the same scale, independent of BCU's code, but not independent of the raw BCData files that every reader uses. This is the same basis on which Andrew accepted battlecatsinfo for bc-calc on 2026-10-21.
- nyanko stays in NOTICE, RECON and the registry citations as a source read for understanding. Nothing from it decides a label.
- The rule is final; to change it, edit the one list.

**D-30. Form count rule kept (Andrew, 2026-10-23; audit m2; superseded by D-60).** The evidence-based rule in D-18 and docs/ID_SCHEME.md stays as it is.

**D-31. Duplicate form names kept (Andrew, 2026-10-23; audit m2).** The stricter rule stays: a form name equal to the previous form's name is left blank. docs/ID_SCHEME.md, D-19 and the `rawio.form_names` docstring now say that this is stricter than nyanko's rule, which drops a repeated name only when the descriptions also match.

**D-32. `stages` and `stage_spawns` are built (supersedes D-14).** Andrew asked on 2026-10-22 to build everything in the v1 spec.
- `stage_id` is the string `<family>-<map>-<stage>` taken from the stage file name (OQ-7). A string, not a number, so that it cannot be confused with another tool's numeric stage IDs, which use other category numbers.
- Sources: BCU (Stage.java, SCDef.java, EStage.java, MapColc.java at 8920447e, read for understanding) and battlecatsinfo's `stage.tsv` at 4baf8c1b, compared value by value by `bc-dataset crosscheck --write-stages` (registry/checks/battlecatsinfo_stage_crosscheck.yml). battlecatsinfo's stage line format was learned from its MIT-licensed display code (`template/js/stage.js`); none of it was copied. nyanko's stage parser was not used (D-29).
- The raw files' own Japanese comment headers name most fields (for example 初登場F, 城連動出現％, ボスフラグ, 強さ倍率). They are cited as supporting evidence in the registry and do not count toward a label.
- Published families: the 18 map-based families whose stages pair with a battlecatsinfo category. Left out: the main chapters (other layouts, hard-coded in BCU) and DM (no second reading). docs/ID_SCHEME.md lists which stage features are and are not in the tables.
- BCU's special case for stages whose base enemy raw value is 317 (Stage.java line 259) is covered by the enemy-base rule: in every such stage in the mirror, the first line's enemy is the base enemy.
- The row-count gate saw `names` grow about threefold when stage names were added; this build was validated without the previous state, and the committed state now holds the new counts.

**D-33. The game's numeric map IDs are not published.** Map_option.csv and Stage_option.csv key maps by a number (collection times 1,000 plus map). Matching JP map names in Map_option.csv with battlecatsinfo's map names pairs each stage family with one collection number (for example RS with 1, RNA with 13, RA with 24). BCU's ID table gives the same numbers for most families, but its codes are its own asset folder names, and for A, NA and RA they do not match the file families literally. One counted source plus a name match is not enough for a suite key, so the number is left out (OQ-24), and with it the Stage_option.csv restrictions.

**D-34. Stage names are added to `names`; schema version 1.1.0.** Stage names come from `StageName_<family>_<lang>.csv` (EX uses the file `StageName_RE`). `names` gains a nullable `stage_id` column and the entity type `stage`. Existing columns, IDs and rows are unchanged, so the change is additive and the table schema version moves from 1.0.0 to 1.1.0. Column order rule refined: only primary key columns and `game_version` come first, so in `stage_spawns` the keys `stage_id, line_index` precede `enemy_id`; no existing table's column order changed.

**D-35. No `in_cat_guide` flag (bc-checklist Q13).** `nyankoPictureBookData.csv` index 0 is 1 for most units, but battlecatsinfo's `cat_guide_ids` list holds units where it is 0, and BCU does not read the file. No source states what the field means, so it is UNKNOWN and not published (OQ-23, HUMAN_VERIFICATION step 13).

**D-36. Rarity names stay unpublished (bc-checklist Q14).** Each region's localizable.tsv holds two rarity label sets that disagree (EN for codes 4 and 5; JP, KR and TW for code 0), and no second source says which one the game shows. Per Andrew's rule for this increment, `units` keeps `rarity_code` only and the names stay UNKNOWN (OQ-16, HUMAN_VERIFICATION step 12). D-21 stands.

**D-37. Golden cases while the data is older than the game (audit m8).** Every golden case records its game version and region, and the harness compares a case only with tables of the same version and region; any other case is reported as waiting, never as failed. `bc-dataset golden` now prints a pass, fail and waiting summary, and a plain note when there are no cases (audit m9). docs/HUMAN_VERIFICATION.md says that in-game checks of today's game wait for current data.

**D-38. Forgejo robots.txt read exactly.** A recon run in GitHub Actions from Andrew's private workspace fetched https://git.battlecatsmodding.org/robots.txt from GitHub Actions on 2026-10-22: HTTP 200, 1,489 bytes, SHA-256 83e400f6d6889795dc289e78c84681912a5816bed8877aebbd2bd05c4cf26102 (rechecked on the capture file). D-2, RECON and HUMAN_VERIFICATION step 11 are updated. The live fetch stays disabled until Andrew decides; asking fieryhenry is on hold by his choice.

**D-39. Audit minor findings, disposition.**
- Fixed with a test: m5 (raw format errors name the file; tests/test_stages.py), m9 (golden CLI; tests/test_golden.py), m10 (fixtures dry-run job in build.yml; tests/test_cli.py).
- Fixed in docs: m1 (caveat, in the audit), m2 (wording, D-31), m6 (part of M3: the 8 generic ability columns and `names.name` are single-source under D-29), m8 (D-37).
- Left as they are: m3 (the claim is scoped and holds under the variation); m4 (the README numbers outside markers are decision numbers, exit codes and similar; the two data facts are stable descriptions of the ID scheme); m7 (range gates from observed distributions are new work beyond this increment; the schemas' minimum and maximum checks stay, and the new stage columns got minimum 0 and `boss_code` maximum 2).

**D-40. State fingerprints are not extended to the stage tables.** The changed-share gate keeps covering units, unit_form_stats and enemy_stats. Stage tables are covered by the row-count, key, schema and cross-region gates. Event stages are reworked often, so a changed-share threshold for them would need real update history first (OQ-22).

## After audit 2 (2026-10-31)

**D-41. cross-checked\* while independence is unproven (Andrew, 2026-10-31, suite-wide).** Andrew decided: when two sources agree but their independence is not shown, the label is `cross-checked*` everywhere, until the second source confirms it worked independently.
- Here the two counted sources are BCU and battlecatsinfo's value-by-value agreement. battlecatsinfo's extractor is not public, so it is not shown that it worked without reading BCU. All 53 cross-checked entries are affected.
- The registry keeps `verification` to the four CLAUDE.md A3 values and adds a boolean `independence_unproven` per column and per ability. The loader recomputes it from `verification_rule` and refuses a wrong value. `_columns` carries it and `verification_shown` (`cross-checked*`). Schema descriptions, the data dictionary, README, ACCURACY, HOW_COLUMNS_WERE_CONFIRMED, ID_SCHEME and STAGE2_REPORT show the asterisk.
- What lifts it: battlecatsinfo confirming that it worked independently (then `battlecatsinfo_xcheck` is added to `verification_rule.independence_confirmed`, which clears the field on every entry that cites it), or a wiki or in-game check of that column (status `confirmed` or verification `verified-in-game`).
- bc-calc, bc-changes, bc-checklist and bc-counters read `independence_unproven`. Additive change: table schema 1.2.0.

**D-42. Audit 2 open items, conservative defaults (2026-10-31).**
- A2-m1: stage rows without a name are documented (ACCURACY caveat `unnamed-stage-rows`), with counts per region recorded in the state summary (`rows_without_name`, state schema 1.1.0) and shown through `make claims`. No names were added, since no source says where they live.
- A2-m3: the evidence cited for `stage_spawns.enemy_id` is the stage pairing rate (stages whose whole enemy list equals battlecatsinfo's, of all paired stages), not the per-line figure, which is 100% by construction.
- A2-m4: plan recorded in OQ-22 and docs/MAINTAINING.md: add a changed-share gate for `stages` and `stage_spawns` once the state holds two game versions of history, with the threshold set from what that history shows. Until then the stage cross-check is rerun by hand after any change to a stage column.

## Stage 2 increment 2 (2026-11-02)

**D-43. Scope (Andrew, 2026-11-02, bc-counters gate 1).** A second Stage 2 increment publishes the fields bc-counters needs, each with BCU's and battlecatsinfo's readings where both exist. What shipped, as additive tables and one additive column (table schema 1.3.0):
- (a) `stage_restrictions` (one row per Stage_option.csv rule and stage it applies to) with `unit_groups` and `unit_group_members`, for the 9 families whose map-number link holds (D-44). These 9 hold every Stage_option.csv rule outside the main chapters.
- (b) `enemy_abilities`: 26 abilities and 9 immunities, normalized like `unit_form_abilities` (D-47).
- (c) `enemies.star_code` (D-48).
- (d) `stage_maps`: star levels and the magnification at each, for the same 9 families (D-45, D-50).
- (e) `stage_families`: battlecatsinfo's English and Japanese labels for all 18 families (D-49).
- Not shipped: a combined restriction per stage and star level (D-46), links and star levels for the other 9 families (OQ-27), the delay ability and the villain trait (D-47), group type 3 (OQ-29), and the other Map_option.csv fields.
- M1 and M2 landed in one commit (6c6dfc2): the new `enemies` column makes the committed samples invalid until they are rebuilt, and the sample tests need non-empty new tables.

**D-44. The link from a stage family to the game's map numbers.** Stage_option.csv and Map_option.csv key a map by a number, collection times 1,000 plus map (BCU `MapColc.getMap`, lines 39 and 42). D-33 left the collection number per family unresolved. Rule, applied by `bc-dataset crosscheck --input` and recorded as `map_links` in registry/checks/battlecatsinfo_stage_crosscheck.yml:
- Candidates are the collection numbers with exactly as many Map_option.csv lines as the family has maps.
- For each candidate, count the family's maps whose Stage_option.csv rules and star list equal battlecatsinfo's map row for the paired category (map.tsv, keyed by battlecatsinfo's own category numbers), and how many of those are informative (a rule, or a star list other than one level at 100%).
- The link holds when one candidate is best alone, has at least one informative agreeing map, and agrees on at least 90% of the family's maps.
- Result, the same in all four regions: EX 4, RA 24, RB 14, RC 2, RN 0, RNA 13, RR 11, RS 1, RSR 36. The other 9 families stay UNKNOWN (OQ-27).
- Label: single-source. The value agreement comes from battlecatsinfo only. BCU's collection numbers (its `idmap`, MapColc.java lines 52 to 70) belong to its own asset folder codes; only one code is tied to a file family in its code (folder N holds stageRN files, line 93), and for RA and RNA the codes do not follow the file names. So BCU supports the formula, not the family link.
- The links are recorded in registry/stage_families.yml; a test checks that file against the committed evidence. D-33 stands: the numeric map number is read, never published.

**D-45. Map_option.csv layout and the BCU pin.** At 8920447e BCU reads the star list from cell 3 on (MapColc.java line 113). BCU commit b0eeed9 (2026-01-13, "fix stage data parsing") moved every Map_option.csv index by one for a newer file layout. The files at ce139aac (14.7.0 and 15.0.0) have the older layout: their own header names cell 2 "星1倍率", and battlecatsinfo's star lists equal cells 2 onward. So the star columns cite BCU at c84cc611 (b0eeed9's parent) for the index, and BCU at 8920447e for how the value is applied (EStage.java). This is the one place where the increment cites BCU at a commit other than 8920447e; when the source data moves to the newer layout, the indices must move with it (docs/MAINTAINING.md).

**D-46. Shape of `stage_restrictions`.**
- One row per rule and stage. A rule written for the whole map (raw stage -1) is listed for every stage file of that map, with `applies_to_whole_map` true. `rule_index` is the rule's position among the file's lines for the same map number.
- Raw 0 means "no limit" in both sources for rarity, deploy limit, cost bounds and group, so those are empty instead of 0 (`zero_null`). Raw star -1 means every star level and is empty; otherwise the column is the star level from 1 (`star_level`; BCU prints star + 1, battlecatsinfo subtracts 1 from the chosen level).
- No combined view per stage and star level is published. Both sources combine rules the same way (BCU Limit.combine, battlecatsinfo Limit.combine), but battlecatsinfo's code follows BCU's line by line, so the rule has no independent second reading; docs/ID_SCHEME.md describes it with citations.
- Rules of collections that no published family links to (the main chapters, collections 3 and 22, and any unlinked family) are counted in data/state/<region>/summary.json, `stage_option_rules`, not published.
- Fail closed: a rule that names a missing map or stage, or a group whose type is not allow or deny, stops the build.

**D-47. Enemy abilities.**
- 35 entries in the registry's `enemy_abilities` list: every ability and immunity BCU's DataEnemy.java reads that battlecatsinfo's enemy.tsv also shows. Ability keys reuse the `unit_form_abilities` keys where BCU uses the same effect; new keys are burrow, revive, kamikaze, barrier, warp, aku_shield and death_surge.
- Parameter columns: the seven of `unit_form_abilities` plus `distance_max` (warp), `distance` (burrow), `count` (burrow, revive) and `hit_points` (barrier, aku shield). A warp's two distances are equal for every warp enemy in the files, and battlecatsinfo shows one, so it confirms both.
- Not published: the delay ability (BCU reads cells 111 and 112 since 2026-04-06; the rows at ce139aac have 110 or 111 cells) and the villain trait (cell 110, JP only, no second reading checked).
- Every entry is cross-checked*: presence agrees on every enemy and parameters on every compared enemy in all four regions (registry/checks/battlecatsinfo_crosscheck.yml, `enemy_abilities`).

**D-48. `enemies.star_code`.** Cell 69 of t_unit.csv. BCU uses it to pick a treasure multiplier (DataEnemy.java lines 245 and 246; Treasure.getStarMulti) and battlecatsinfo the same way (template/js/unit.mjs lines 2309 to 2319). Code 1 is the starred-alien multiplier in both; codes 2 to 4 select three further multipliers that BCU names only gods[0] to gods[2], so no name is published for them (OQ-30). Added as the last column of `enemies`.

**D-49. Stage family labels.** Only battlecatsinfo names the groups of stages (data/stage_scheme.json, categories.default, in English and Japanese). They are attached to families through the enemy-list pairing that already backs `stage_id`. Single-source, shown as community labels, not game text. BCU's group names come from its assets, not its code.

**D-50. How star levels apply, only as far as the sources agree.** Both sources multiply a spawned enemy's hit point and attack magnification by the star level's percent / 100 (BCU EStage.java lines 34, 79 and 80; battlecatsinfo template/js/stage.js lines 935 and 1349). They differ on two points, so the docs do not describe them: the enemy-base line (BCU applies the multiplier, line 116; battlecatsinfo passes 100) and the castle's hit points (battlecatsinfo multiplies them, line 1214; BCU does so only for one main-chapter collection, ECastle.java line 30). OQ-28.

**D-51. Words and versions.** The sources say star (BCU `stars`, the file header 星, battlecatsinfo ★); Andrew's request says crown (star). Columns use `star_`; docs mention "crown" once as the request's word. Table schema 1.3.0, state summary schema 1.2.0 (new `stage_option_rules`), new registry/stage_families.yml (schema 1.0.0). The check files keep schema 1.0.0 and gain keys.

**D-52. ship-check size limit for the registry.** registry/columns.yml grew to about 313 KB with the new columns and abilities, each with quoted source lines, over the 256 KB data-file limit meant to stop raw dumps. Instead of raising the limit for every file, tools/ship_check.toml gains `allowed_large_files`, a list of exact paths, holding only registry/columns.yml; tools/ship_check.py reads it as optional (default empty), and a test checks that only the listed path is let through.

## After audit 3 (2026-11-05)

**D-53. battlecatsinfo is a consistency check, not a second source (Andrew's rule of 2026-10-31, D-41).** Andrew asked battlecatsinfo on its issue https://github.com/battlecatsinfo/battlecatsinfo.github.io/issues/50 (opened 2026-11-04) whether its tables were made independently of Battle Cats Ultimate. Its main developer, ianfun, answered (text pasted by Andrew from GitHub's notification email on 2026-11-05; the comment could not be read through the API from this sandbox): "In the early stages of this project, most of the formulas were indeed referenced from the Battle Cats Ulimate project, but we also ensured the reliability of our data through in-game verification. We also referenced some online sources, including one by 7 / Shichi, etc. However, not all of our data are 100% verified." They also asked to be credited as battlecatsinfo ("We usually call it \"中文網\" in Chinese for short").
- Andrew's rule decides it: an entry stays cross-checked\* only until the second source confirms independence, and if that source ported from BCU, the entry drops to single-source. Two readings that share BCU's formulas are not independent (CLAUDE.md A3).
- `verification_rule.independent_sources` now lists `bcu` only; `battlecatsinfo_xcheck` moves to the new `consistency_checks` list (registry schema 1.1.0, additive). All 108 entries that were cross-checked\* are single-source, with `independence_unproven` false; the field stays, so readers of `_columns` keep working. Count today: cross-checked 0, cross-checked\* 0, single-source 282.
- Their in-game checks are real but are neither stored here nor named per value, so nothing becomes verified-in-game (A3 needs an observation stored in tests/golden/).
- The comparison with battlecatsinfo, its check files and the tests that require at least 99% agreement stay, as a consistency check: a wrong raw index, scale or file layout still shows up as disagreement. The family to map-number link (D-44) was already single-source and is unchanged.
- Credit stays "battlecatsinfo", as asked; NOTICE adds its Chinese short name 中文網.
- Table schema 1.3.1 (patch: only the label text inside column descriptions changed). Outputs rebuilt from the same fetch of ce139aac; the check files are byte-identical.

## Wiki sample (2026-11-06, recorded 2026-11-09)

**D-54. The recorded wiki sample is a second source, with the asterisk (Andrew's rule of 2026-10-31, D-41).** HUMAN_VERIFICATION steps 1, 2 and 4 were done on 2026-11-06 by the orchestrator through Andrew's Chrome: read-only /wiki/ pages, no sign-in, no edits, each row's revision link built from the page's own revision number (`wgRevisionId`), never fetched. The filled sheets replaced registry/checks/wiki_sample_units.csv, wiki_sample_enemies.csv and wiki_sample_stages.csv after a check that only the empty columns changed (same rows, order, keys and dataset values). Results: units 180 of 180 match; enemies 71 match and 9 not shown; stage spawn lines 107 match and 18 not shown; 0 differ.
- Rule applied: Andrew decided on 2026-10-31 that agreement without shown independence is cross-checked\*, and applied it the same day to bc-calc's Battle Cats Ultimate plus wiki formulas. So the sample is a source: `wiki_sample` joins `verification_rule.independent_sources` (registry schema 1.2.0), and a column whose sheet passes its rule cites it and is cross-checked with `independence_unproven` true. The wiki is not listed under `independence_confirmed`: its values may come from the same reading of the game files.
- Columns where every sampled row matches: 9 in `unit_form_stats` (hp, knockbacks, speed, attack_1_damage, time_between_attacks_frames, range, cost_eoc1_raw, recharge_frames, foreswing_frames) and 7 in `enemy_stats` (hp, knockbacks, speed, attack_1_damage, range, money_drop_raw, foreswing_frames). `enemy_stats.time_between_attacks_frames` has 9 not-shown rows and stays single-source.
- Registry status stays single-source for all of them. The spec's `confirmed` needs two independent sources plus the sample; independence is not shown, so the status does not move. ACCURACY says so.
- The sample is EN 14.7.0 against today's page revisions; every value matched, so no sampled value changed between them. Wiki licence: CC BY-SA 4.0 (siteinfo, read 2026-10-23; OQ-10 settled). Only values and revision links are recorded, with credit in README and NOTICE.
- `tests/test_wiki_sample.py` checks that `wiki_sample` is cited exactly where a sheet passes, that every row has a revision link, and that no row differs.

**D-55 (for Andrew). When a stage spawn column counts as sampled.** The stage sheet has rows the wiki does not show: the three 27,000-frame Ms. Sign filler lines (the wiki leaves them out), a Ms. Sign line missing from one infobox, an enemy-base line with no spawn time, and one line under a base hit point trigger with no time (OQ-8). None differs. Options:
1. Default, applied: a column counts when no row differs, at least 20 rows are shown and match, and no not-shown row is itself an open question about that column. Result: spawn_count (22 shown), magnification_hp_pct (21), base_hp_trigger (22) and boss_code (22) are cross-checked\*; first_spawn_frames (20 shown, 5 not) stays single-source, because one of its not-shown rows is OQ-8.
2. Looser: drop the last condition; first_spawn_frames is cross-checked\* too.
3. Stricter: every row must match, as for units; no stage column counts until the wiki shows the filler lines, which it never does.
Recommended: option 1. It counts what was compared and holds back the one column with an open question. **Confirmed by Andrew on 2026-11-11, as applied.** The rule is coded in tests/test_wiki_sample.py (`STAGE_MIN_SHOWN`, `STAGE_HELD_BACK`); change those and the registry together.

**D-56. What the wiki sample showed that is not a label.**
- Attack cooldown: the dataset's `time_between_attacks_frames` is raw x2, as BCU counts it. The wiki's Attack Timings page ([revision 289931](https://battlecats.miraheze.org/w/index.php?title=Attack_Timings&oldid=289931)) gives the game's attack cooldown as that value minus 1 (0 stays 0), and every sampled cat page's "Attack CD" is the dataset value minus 1 (Fortressy 0 and 0). The data is not changed; the column's meaning, for cats and enemies, now says which convention it uses. Tools that compute an attack cycle or damage per second from it (bc-calc, bc-counters) should check it against the 2x - 1 rule.
- Numbering: units match the wiki's Cat Release Order ([revision 514398](https://battlecats.miraheze.org/w/index.php?title=Cat_Release_Order&oldid=514398)), which settles OQ-6 and HUMAN_VERIFICATION step 5. Enemies are numbered 2 higher on the wiki (Enemy Release Order, [revision 514267](https://battlecats.miraheze.org/w/index.php?title=Enemy_Release_Order&oldid=514267): IDs 0 and 1 are "Empty", Doge is 2; all ten sampled enemies). README and ID_SCHEME say so; `enemy_id` does not change. Correction (2026-11-11): only the Enemy Release Order adds 2; the version update pages list new enemies by `enemy_id` itself (Deathshund 744 on Version_14.7_Update, 746 on the Enemy Release Order). README and ID_SCHEME now say which page uses which.
- Enemies 595 and 601 have stats but no EN name in these files; the wiki calls them Tiger Doge and Secret Crush Base. Names are not copied from the wiki, so they stay unnamed; ID_SCHEME notes it.
- OQ-8 gains one open point (An Encounter With Sin, Doge Dark under the 99% trigger with no time on the wiki), not settled.
- Step 16 (one map, RN map 37): crown magnifications match `stage_maps`, and base hit points do not change with the crown. Step 8, Axe Cat part: Red only, as the dataset has.
- Table schema 1.3.2 (column descriptions only: labels and the cooldown wording). Outputs rebuilt from the same fetch of ce139aac; the battlecatsinfo check files are unchanged.

## Live data, increment L1 (2026-11-09 to 2026-11-11)

**D-57. BCData's maintainer agreed; credit wording; the route (Andrew, 2026-11-09).** fieryhenry answered Andrew's message on 2026-11-09 (text pasted by Andrew; kept in his private workspace as captures/2026-11-09-fieryhenry-reply.md). Automated fetches from his Forgejo are fine ("my server should be able to handle that"); publishing derived tables is fine with credit; for his part there is no licence or terms ("the data is from the game so don't worry about a license or terms (from me anyway)"). His suggested credit, used verbatim in README, NOTICE and every release README: "game data sourced from [BCData](https://git.battlecatsmodding.org/fieryhenry/BCData) which is hosted by [fieryhenry](https://codeberg.org/fieryhenry)".
- Licence evidence for BCData is now his statement (docs/RECON.md section 5). The caveat stays: the game data is PONOS's, and the non-affiliation text and takedown notice stay as they are.
- Route (Andrew, 2026-11-09): his Forgejo by git, not his GitLab mirror. gitlab.com's robots.txt disallows `/api/v*` (where the mirror's archives are) and the `.git` clone paths for every user agent; Forgejo's robots.txt disallows web paths only, not git's fetch paths, which is what the message to him promised.
- Publishing stays off: BC_DATASET_PUBLISH stays unset until launch. D-2 and D-3 are settled by this; HUMAN_VERIFICATION step 11 is done.

**D-58. How `fetch --source forgejo` reads BCData.** A one-off layout check in GitHub Actions (2026-11-09, Forgejo HEAD 8644713, 608,331 files) found version folders at `game_data/<region>/<version>/` with the GitHub copy's inner layout, a `metadata.json` at the top and no `latest.txt`. The fetch:
- `git init`, then one `git fetch --filter=blob:none --depth 1 origin <HEAD or full commit id>`: the commit and its trees, no file contents.
- Versions from the tree (`git ls-tree` of `game_data/<region>/`, names made of digits and dots), never latest.txt and not metadata.json, so no extra request; `--select newest` (default) or `all`, `--min-version`.
- One sparse checkout (non-cone) of only `rawio.PARSER_FILES` in only the chosen folders, which git fetches in one batch. Identical files in many versions share one blob, so a survey of many versions costs little more than one.
- `GIT_HTTP_USER_AGENT` names this repo; `GIT_NO_LAZY_FETCH=1` on every other git call (git 2.44 and later honour it); no retry; an HTTP 403 or 429 in git's output stops the run with exit code 4. No web path (raw, archive, API, release) is used; a test checks the module for them.
- The manifest records `folder_paths`; `build` refuses an input with more than one version of a region, since a build is one version per region.
- The github-mirror source and the scheduled build workflow are unchanged until the live build has been validated (L2). The default `--source` stays github-mirror for the same reason.

**D-59. `bc-dataset survey`.** For every raw file the parser reads, per version folder: files, lines and data rows, rows per file for file families, fields per row (split as the parser splits), the header row of the three option files (column names only), and quirks (byte order mark, line ends, final newline, non-UTF-8, blank lines, comment tails, trailing delimiters, non-integer cells, the delimiter of name files, stage name end markers). For t_unit.csv only the field counts of its 2 numeric header lines. No other line content is written; a test checks that no fixture value or name appears. Schema: schemas/survey.schema.json. Families of files (unitNNN.csv, Unit_Explanation, each stage family) are summed, not listed file by file, to keep the output reviewable.

**D-60. Form count from nyankoPictureBookData.csv (HUMAN_VERIFICATION step 3; supersedes D-18 and D-30).** The orchestrator's wiki reading of 2026-11-09 showed that a name or description in the files is not evidence of a form: Coastal Explorer Kanna (en 714, [revision 505666](https://battlecats.miraheze.org/w/index.php?title=Coastal_Explorer_Kanna_(Uber_Rare_Cat)&oldid=505666)) and Baozi Cat (jp 202, [revision 478714](https://battlecats.miraheze.org/w/index.php?title=Baozi_Cat_(Special_Cat)&oldid=478714)) have 2 forms, the old rule gave 3.
- What the game uses: BCU decides forms by counting a unit's animation folders (Unit.java lines 127 to 132 at 8920447e), which BCData does not hold. BCSFE-Python (fieryhenry's save editor, GPL-3.0, at 85fb94cb, read only) reads `nyankoPictureBookData.csv` cell 2 as `total_forms` (cat.py lines 299, 324, 334). In the files it is 2 for Kanna and Baozi Cat, 3 for Kasa Jizo in en 14.7.0 and 4 in jp 15.0.0 (Ultra Form in 15.0), and it never exceeds the raw row count. It agrees with the old rule on every unit except the name-only cases (en 714, jp 202, kr 635 and 648, tw 77 and 622) and three unnamed units outside the Cat Guide (479, 567, 673).
- Rule: count = that cell; 1 to the raw row count or the build stops; a unit with no row (the file is shorter than the unit list in en, kr and tw 14.7.0) uses the unitbuy fallback without names.
- Heracrist (471, [revision 506993](https://battlecats.miraheze.org/w/index.php?title=Heracrist_(Uber_Rare_Cat)&oldid=506993)), "True Form added in Version 13.6": the JP files gain it exactly then (picture book 2 and no evolution cells at JP 13.5.0, mirror commit e0a1c64; 3 and evolution cells at JP 13.6.0, commit 94f229d), but the en, kr and tw 14.7.0 files have no trace of a third form (picture book 2, no evolution cells, no third name). No rule on these files can find it there, so it stays 2, recorded as `open`; the live data (L2) will show when those regions' files gain it. The other eight wiki cases (forms added in 15.0 to 15.7) match.
- Label: single-source. BCSFE is one reading; it is not added to `independent_sources`, because whether its knowledge of the file comes from a decompilation is not shown (CLAUDE.md section 3, as for nyanko in D-29). The wiki cases are recorded in registry/checks/wiki_form_counts.csv and tested against the committed state (tests/test_form_counts.py).
- Effect on the committed build: en 714, jp 202, kr 635 and 648, tw 77 and 622, en, kr and tw 479 and 567, and 673 in all four regions lose a form; registry/regional_differences.yml was regenerated from the build (its form-count entries now come from the regions' own picture book files). Registry schema 1.3.0 (new source key `bcsfe`).

**D-61. Placeholder unit files are left out (settled: Andrew kept the default on 2026-11-19, D-71).** HUMAN_VERIFICATION step 9 (OQ-18), from the orchestrator's wiki reading of 2026-11-09: the wiki's Stealth Cat (`unit_id` 788, [revision 505198](https://battlecats.miraheze.org/w/index.php?title=Stealth_Cat_(Special_Cat)&oldid=505198)) is "exclusive to the Korean version", and its stats (450 HP, 200 attack, 1 knockback, range 160, speed 15, 36.67 s recharge, cost 360, foreswing 10f) are kr 14.7.0's; en, tw and jp unit789.csv hold the Cat's values.
- Default, applied: a unit is a placeholder in a region when its file has as many rows as unit 0's, each row gives the same published values (stat columns and abilities) as unit 0's row in the same position, and the region's name file gives it no name. It gets no row in any unit table; the ID stays reserved. Comparing published values, not raw cells, is needed because these files carry newer default cells (-1 at 55 and 57, 1 at 63) that unit 0's shorter rows lack.
- Effect on the committed build: unit_id 155 in all four regions, 788 in en, tw and jp, and 497 to 500 and 741 to 745 in jp (whose only names are placeholder text) are left out. Every one has the Cat's values and no name.
- Options: (1) the default; (2) publish them with a new `is_placeholder` column (additive schema change); (3) publish them unchanged, as before, with the caveat only.
- A unit the game really has that copies the Cat's stats and has no name in the region would be dropped; none is known.
- Wiki check (orchestrator, 2026-11-11): none of these is a playable unit in the regions where it is left out. 155 Chicken Cat is marked removed and Japan-only ([revision 516361](https://battlecats.miraheze.org/w/index.php?title=Chicken_Cat_(Uber_Rare_Cat)&oldid=516361)); 497 to 500 (Shakurel Planet collaboration, [revision 426264](https://battlecats.miraheze.org/w/index.php?title=Shakurel_Cat_(Special_Cat)&oldid=426264)) and 741 to 745 (Tower of Saviors collaboration, [revision 514170](https://battlecats.miraheze.org/w/index.php?title=Voluptuous_Peony_-_Daji_(Uber_Rare_Cat)&oldid=514170)) are exclusive to the English version, so jp lacks them; 788 is Korea-only. The default stays applied; Andrew has been told and has not answered yet. (He answered on 2026-11-19: keep the default. See D-71.)

**D-62. Stage restriction check (HUMAN_VERIFICATION step 15, unit group part).** The wiki page for RC-081-01 The Nutcracker Witch (Merciless) ([revision 509336](https://battlecats.miraheze.org/w/index.php?title=The_Nutcracker_Witch_(Merciless)&oldid=509336)) says Li'l Homura may not be deployed; the dataset's unit group 2 denies units 289 (Homura Akemi) and 300 (Li'l Homura) on that map. Partial confirmation: the page names only Li'l Homura. D-55 (when a stage spawn column counts as sampled) keeps its default; Andrew has been told.

## Live data, milestone L2 (from 2026-11-11)

**D-63. What changed in the raw layouts from 14.7.0 on, and the parser changes.** Source: the survey of 2026-11-11 (bc-suite-wip run 43016863661; Forgejo 8644713; 55 version folders: en 14.7.0 to 15.6.1, jp 14.7.0 to 15.7.2, kr and tw 14.7.0 to 15.6.1). Per file family, with the first version showing each change:
- Forgejo's en, kr and tw 14.7.0 match the GitHub copy's in every surveyed fact, down to byte counts.
- **Map_option.csv**, the one change that moves cells the dataset reads: 17 cells up to 15.0.x; 18 from 15.1.0 (`裏星解放` inserted at cell 2, so the stars move from cells 2 to 5 to cells 3 to 6; the second `XP2倍広告` is renamed `生産額倍率`); 19 from 15.3.0 (`統率力フラグ` before the map name); 20 from 15.6.0 (`ステージ全表示設定`). Same versions in all four regions. Change: the file is read by its header row. `rawio.MAP_OPTION_HEADERS` lists the four headers seen; the star count and stars are found by name (`星解放`, `星1倍率` to `星4倍率`); any other header, or a line with a different number of cells from its header, stops the build. Sources: the file's own header rows, and BCU at 8920447e, which reads the newer layout (MapColc.java line 110 star count from cell 1, line 113 stars from cell 3, line 118 cell 2 as a flag); c84cc611 read the stars from cell 2 (D-45). The registry keeps the 17-cell index as raw_index, a test checks it against the old header, and the crosscheck's map links use the same reader.
- **t_unit.csv**: 110 cells per row (and in both numeric header lines) up to 14.7.x, 111 from 15.0.0, 113 from 15.3.0. The new cells come at the end: BCU at 8920447e reads cell 110 as the villain trait and 111 and 112 as the delay ability (D-47), with every earlier cell where it was. The dataset reads no cell past 109, so no parser change; the new cells stay unpublished (D-47).
- **unitNNN.csv**: rows of 118 and 119 cells appear in 15.6.0 (the longest before was 117). BCU at its newest commit (07c45ac, 2026-11-01; DataUnit.java unchanged since 8920447e) reads no cell past 111 for these, and the dataset reads none past 116, so no parser change; the new cells are UNKNOWN (OQ-33). That the earlier cells did not move is checked by the battlecatsinfo comparison of the live jp build (its tables are jp 15.7.1), which the build job runs (docs/LIVE_DATA.md); until that comparison is read, this rests on the cells being added at the end of the row, as every earlier change to this file was.
- **Stage files**: RR spawn lines with 13 cells (jp 15.1.1, others 15.2.0) and RV stage lines with 12 and 13 cells (15.3.0). Other families already had lines of these lengths at 14.7.0 and the parser reads them; no change.
- **New stage family RPR** (stageRPR files and StageName_RPR, 15.6.0 in all regions). Not in the published families: it has not been paired with battlecatsinfo, so it is listed under files not read and left out (OQ-32).
- **No change**: unitbuy.csv (63 cells), unitlevel.csv, nyankoPictureBookData.csv (8 cells; shorter than the unit list in en, kr and tw 15.0.x and 15.6.x, where the fallback of D-60 applies), Stage_option.csv and Charagroup.csv (same headers; Charagroup rows only differ in member counts), Enemyname.tsv, Unit_Explanation and StageName files (more rows and names only). Unit file numbers have no gaps in any folder.
- Tests: fixtures in the 17-cell (en) and 20-cell (jp) layouts; every known header gives the same stars; an unknown header and a line that does not fit its header both stop the build.

**D-64. A parser check over every version.** `bc-dataset build --folder <name>` builds one folder of a many-version input. docs/LIVE_DATA.md job 3 builds and validates each of the 55 folders on its own, to show the parser accepts all of them, not only the newest. It publishes nothing; validation there has no previous state and no second region, so only the per-region gates run.

**D-65. Wiki results of 2026-11-09 and 2026-11-11, folded in** (orchestrator through Andrew's Chrome, read-only pages, revision links in each row; capture kept in Andrew's private workspace). None changes a value; labels stay as they were, since each check covers a handful of rows (the wiki-sample rule of D-54 and D-55 needs a full sheet).
- Step 15 done: `deploy_limit` matches on RS-196-00 (5) and RA-053-00 (1), `rarity_mask` 6 matches "Only Special and Rare" on RS-130-00, and RC-081-01's group partly (D-62). registry/checks/wiki_stage_restrictions.csv. The wiki's wording "Max # of Deployable Cats" does not settle OQ-31.
- Step 17 done: 8 enemies, 9 abilities (warp, burrow, revive, aku_shield, surge, curse, barrier, toxic, dodge), every parameter matches. registry/checks/wiki_enemy_abilities.csv. Recorded as check rows, not golden cases: they are wiki values for EN 14.7.0 checked against the build, not in-game observations (A3).
- Step 18 done, OQ-30 settled as far as names go: code 1 Starred Aliens (Anti-Starred Alien treasures), 2 to 4 The Cat God, Cat God and Final Boss Giga-God (Cats of the Cosmos chapter 1 to 3 Mystery Mask treasures). BCU agrees on the mechanism (Treasure.java lines 457 to 462: code 1 uses its starred-enemy treasure, codes 2 to 4 gods[0] to gods[2]) but names nothing; the names are the wiki's. The column keeps codes only; its meaning text names them (table schema 1.3.3, descriptions only).
- Step 16, second map: RN map 0 (Earthshaker, revision 508812): x1.0, x1.5, x2.0, x3.0 against `stage_maps` 100, 150, 200, 300, base 60,000 hit points at every crown. With RN 37 (D-56), two maps with different patterns match. OQ-28 is settled for "the crown multiplies spawned enemies' hit points and attack; the base's hit points do not change" on these maps (wiki and BCU); whether the enemy-base line itself is multiplied stays open, so the caveat narrows but stays.
- Audit 2, item 1 (Labyrinth) settled: the wiki's Underground Labyrinth page (revision 510178) lists 113 possible stages, 100 used per event, so `L-000-100` to `L-000-112` are real alternates and stay in `stages`.
- Two semantics notes, documented in the column meanings and ID_SCHEME, no data change: on stages whose enemy base is a dummy with unlimited hit points (RR-000-00 Crimson Trial, revision 271565), the wiki reads `base_hp_trigger` as damage taken, not a percent; and many stages carry a Ms. Sign line first spawning at 27,000 frames that the wiki leaves out unless it spawns as a boss (the orchestrator counted 3,466 of 5,025 en 14.7.0 stages).
- Two name differences from a 20-unit spot check, not treated as errors yet: unit 76 forms 2 and 3 ("Divine Thundia", "Ultimate Thundia" against the wiki's names ending in β) and unit 324 form 1 ("Zamboney Cat" against "Cleanerbot Cat"). The live build job writes their en names to name_checks.csv (docs/LIVE_DATA.md); if the newest files carry the wiki's names, they were renames after 14.7.0.
- Enemy numbering corrected earlier (2691081) and D-55 confirmed by Andrew (2026-11-11).

**D-66. The stat file's rows bound the form count; placeholders compared by listed forms.** The every-version check (bc-suite-wip run 43120101880, D-64) built 45 of 55 folders; en 15.1.0, 15.1.1, 15.2.0 and 15.3.0 and kr and tw 15.1.0, 15.2.0 and 15.3.0 stopped with "nyankoPictureBookData.csv gives 2 forms for a unit file with 1 rows". In those versions a unit's picture book row already counts a second form while its stat file holds one row (from 15.4.0 on the build passes again, and jp passes in every version).
- Rule: the form count is the picture book count, but never more than the stat file's rows (at most 4): a form with no stats cannot be listed. Each such unit is recorded in the state summary as `forms_beyond_stat_file` (unit_id, picture book forms, stat file rows; state schema 1.3.0), so the gap is visible. A count below 1 or above 4 still stops the build, and the error now names the unit_id and both files.
- Effect on the newest versions: none (their builds passed with the stricter rule, so no unit there is affected).
- Placeholder rule (D-61) refined: the listed forms are compared with unit 0's forms in the same positions, instead of every raw row. The live comparison showed jp 15.7.2 unit 740 with the Cat's values in both listed forms and no jp name (in en it is a real unit with its own name and stats), which the row-by-row rule missed because the files differ in later rows. This removes jp 740 from the newest jp output; no other unit in any newest build is affected (checked against the live tables).

**D-67. The live comparison with battlecatsinfo, item by item** (run 43120088043; ours en, kr, tw 15.6.1 and jp 15.7.2, battlecatsinfo at 4baf8c1b built from jp 15.7.1 and tw 15.5). Gates: every gate passed, also against the committed 14.7.0 state. Everything not at 100%:
- `unit_form_stats`, jp 99.9%: unit 740 only, the placeholder fixed in D-66. en, kr and tw: 100%. So the cells read from the longer unit rows of 15.6 did not move (D-63).
- `units.form_count`, en and kr 99.2%, tw 99.1%: units 401 (Voli: the wiki dates its Ultra Form to 15.7, so 3 in 15.6.1 and 4 in jp 15.7.2 are both right), 471 (Heracrist: still 2 in the en, kr and tw 15.6.1 files, 3 in jp; stays open, OQ-5), 472, 479, 567, 746, 754 (third forms in battlecatsinfo's JP-based count but not in these regions' picture book files), tw 77 (the name-only case of D-60). Regional or version differences, not errors under the rule.
- `units.max_plus_level`, en and kr 99.1%, tw 99.9%: regional plus-level caps (OQ-17); jp agrees fully.
- `names`, jp and tw 99.5%: battlecatsinfo shows English names for jp unit 213 and Korean or Japanese ones for tw 139 and 213 (its own fallbacks), and keeps invisible variation selectors in some names (for example jp 841, 846, 849) that this dataset strips (D-19).
- `stages.stage_width`, en, kr and tw 99.8%: RA-078-05 to -12, where the en, kr and tw files give wider stages than jp's (jp equals battlecatsinfo): a regional difference in the files.
- jp `stages` 99.5% to 99.6% (`enemy_base_hp`, `max_enemies`, `stage_width`): RC-101, RC-105 and RC-214, which have no jp name in 15.7.2 while en 15.6.1 equals battlecatsinfo for them; the jp 15.7.2 files changed these maps after 15.7.1. A version difference, not a reading error (every other column of the same files agrees).
- Stage names, jp 99.3% and tw 99.9%: spaces at the start or end of battlecatsinfo's names, and one character variant (RNA-017-05).
- Map links: RND now meets the D-44 rule in all four regions (collection 34; en, kr and tw 33 of 35 maps agree, 13 informative; jp 37 of 37), which battlecatsinfo's newer data could not show against 14.7.0. registry/stage_families.yml records it, so RND's maps get `stage_maps` rows (single-source, like the other links). OQ-27 now lists 8 families.
- The live check files are committed (registry/checks/battlecatsinfo_*crosscheck.yml) as the evidence for the RND link. The tables, samples and state in the repo move to the live data with the final build job's output (docs/LIVE_DATA.md job 4).
- Names: en 15.6.1 has "Divine Thundia β", "Ultimate Thundia β" (76) and "Cleanerbot Cat" (324), so both differences in the 14.7.0 spot check were renames after 14.7.0 (D-65).
- Added by audit 4 (A4-m3), from the committed check files and the audit's re-derivation from the live raw files: three items below 100% were not listed above. `stage_spawns.boss_code`, en, kr and tw: RS-267-02 line 0 is 0 in these regions' files and 1 in jp 15.7.2, which equals battlecatsinfo (a regional or version difference). `respawn_min_frames` and `respawn_max_frames`, all four regions: RSR-021-02 line 3 holds its minimum above its maximum in the raw cells (2,200 and 2,100 frames after x2); this dataset publishes them as they are and battlecatsinfo shows them the other way round; which the game uses is UNKNOWN (OQ-34). `stage_maps` stars, en, kr and tw: RND maps 13 and 14 have 1 star level in these files and 2 (100%, 120%) in jp 15.7.2, which equals battlecatsinfo; these are the two maps behind RND's "33 of 35" above.

## Live data in the repo (first made 2026-11-15; redone 2026-11-19 after a workspace reset)

The commit that first made this change (2026-11-15) was lost when the workspace was reset; the repo was restored from its backup at 9d8aafd and the change was redone on 2026-11-19 from the same inputs, each fact checked against the run outputs again.

**D-68. The repo moves to the live data.** The final build job (bc-suite-wip run 43124596021, at 9d8aafd; Forgejo 8644713, retrieved as recorded in each PROVENANCE.json) passed every gate against the committed state (en, kr and tw 14.7.0, jp 15.0.0), and its repo.patch (LATEST.json, samples/, data/state/ and the two battlecatsinfo check files; nothing else) was applied unchanged. Its four zips (en, kr and tw 15.6.1, jp 15.7.2) are the ones handed to the sibling tools; LATEST.json holds their hashes and published: false. The every-version check on the same commit built and validated all 55 folders (run 43124610164).
- Docs: `make claims` moved every claim marker to the live build. README (the scope caveat, the data version text, the consistency-check versions, the release tag example and the credit line), docs/ACCURACY.md, HOW_COLUMNS_WERE_CONFIRMED.md, FAQ.md, HUMAN_VERIFICATION.md and ID_SCHEME.md state the live versions. Labels do not change: battlecatsinfo stays a consistency check (D-53), and the wiki sample stays as recorded against EN 14.7.0 (D-54); the docs say so wherever a reader could take it for a check of 15.6.1 values. docs/STAGE2_REPORT.md keeps 14.7.0 and 15.0.0 in its historical line, and says its claim markers follow the current build. Two FAQ answers that were out of date (form counts from names, before D-60; no stage restrictions, before the second increment) were corrected.
- registry/checks/wiki_form_counts.csv gains 44 rows: each of its 11 units in en, kr and tw 15.6.1 and jp 15.7.2, the form count read from the four zips' `units` and `unit_forms` tables, the expectation from the wiki's version dates. Every wiki case matches (41 rows); Heracrist (471) stays open (OQ-5), with 2 forms in en, kr and tw 15.6.1 (picture book 2 and no `forms_beyond_stat_file` entry) and 3 in jp 15.7.2. tests/test_form_counts.py checks the new rows against the committed state; the 14.7.0 and 15.0.0 rows stay and are skipped.
- The scheduled build workflow asks Forgejo (`bc-dataset upstream --source forgejo`: one `git ls-remote`, the same User-Agent, 403 or 429 stops with exit code 4) and fetches with `--source forgejo --select newest`. Left on the GitHub copy it would see LATEST.json's Forgejo commit as a change, build 14.7.0 again and fail the version gate. `upstream` gained `--source` (default github-mirror, as for `fetch`), and also counts a LATEST.json built from another source repository as a change; tests run it on a local file:// repository, like the fetch tests, and check the 403 and 429 stop. Publishing stays off (BC_DATASET_PUBLISH unset). docs/MAINTAINING.md, FIRST_RUN_CHECKLIST.md (a forced run would rewrite LATEST.json's hashes, so the first run is not forced) and LIVE_DATA.md follow.

## After audit 4 (2026-11-25)

Andrew decided audit 4's open items on 2026-11-25 (orchestrator's message); these are the builder's changes for them. Not audited.

**D-69. `_columns` gives the real cell and the header name (A4-m6; Andrew: "real cell + header name").**
- New `_columns` column `raw_header` (table schema 1.4.0, additive): the cell's name in the first line of the raw file, for the three files whose first line names their cells (Map_option.csv, Stage_option.csv, Charagroup.csv); empty for every other column. For those columns `raw_index` is now the cell of that name in the file the build read (`build.header_cells`). A zip built from the 20-cell Map_option.csv of 15.6.1 or 15.7.2 says star 1 is cell 3 (星1倍率); one built from the 17-cell layout says cell 2. `output.columns_rows` refuses a header column without its cell, so the registry's index can never stand in for it.
- The registry (schema 1.4.0) gives `raw_header` to the 17 columns read from these files, and `raw_index_by_layout` to the five Map_option.csv columns: star_count is cell 1 in all four layouts; star k is cell k + 1 in the 17-cell layout and k + 2 in the 18-, 19- and 20-cell layouts. raw_index stays the 17-cell cell, and the notes say which layout it is. A test computes both from `rawio.MAP_OPTION_HEADERS`; the loader refuses a column of these files without raw_header.
- Other columns: no other published column's raw_index depends on the layout. Stage_option.csv and Charagroup.csv have one header each in all 55 surveyed folders (D-63), and t_unit.csv and unitNNN.csv only grew at the end of their rows. The two option files are still treated the same way: their columns carry raw_header, and because they are read by fixed index, a header whose name is missing or not at the registry's index now stops the build (exit code 2), the guard Map_option.csv got after A3-M2. The Map_option.csv `not_published` indices are 17-cell cells too; its reason now says so and names the cells added later.
- Fixtures: the SYNTHETIC Stage_option.csv and Charagroup.csv first lines are now the real files' column-name rows (names only), so the check runs on them.
- samples/*/_columns.* were rewritten from the registry for the live folders' layout (20-cell Map_option.csv in all four): the only change is the empty `raw_header` column in those 20 rows (none is read from a header-row file) and schema_version 1.4.0. No table changed. The handed-over zips keep the old `_columns` until the launch build (D-72).
- Tests: tests/test_stage_options.py (all four layouts; the fixture builds; a missing header cell; a moved Stage_option.csv or Charagroup.csv cell).

**D-70. Stale regional differences pruned, and the regions gate warns about them (A4-m7; Andrew: prune).**
- Checked again on 2026-11-25 against the four handed-over zips (run 43124596021): of the 26 entries in registry/regional_differences.yml, 16 occur between en, kr and tw 15.6.1 and 10 do not: `max_plus_level` of units 202, 342, 375, 635 and 689, en against tw and kr against tw. Those 10 were removed. The regions gate passes on the zips with the 16 left, and no difference is unlisted.
- The file's note now says the 16 were seen in ce139aac (14.7.0) and in Forgejo 8644713 (15.6.1). OQ-17 and HUMAN_VERIFICATION step 10 no longer use a plus-level cap as their example.
- `validate.check_regions` can now collect a listed difference that does not occur between two regions it compared, and `bc-dataset validate` prints it as a warning on stderr (exit code unchanged). It costs no extra pass: the gate already computes every difference. Pairs on different game versions are not compared, so their entries are not reported. Test: tests/test_build_fixtures.py::test_regions_gate_warns_about_a_difference_that_no_longer_occurs.
- No table changes.

**D-71. D-61 settled by Andrew (2026-11-19, recorded 2026-11-25 from the orchestrator's note).** Andrew kept the default of D-61: unit files that only repeat the Cat's values and have no name in the region stay out of every unit table, and their `unit_id` stays reserved (nothing is renumbered), with D-66's refinement (listed forms compared). Options 2 (an `is_placeholder` column) and 3 (publish with the caveat only) are not taken. D-61 is removed from every "for Andrew" list (DECISIONS, OPEN_QUESTIONS OQ-18, HUMAN_VERIFICATION step 9, ID_SCHEME, PROGRESS). No table changes. The jp unit 740 wiki check in audit 4's "Needs a browser or a human" list stays open: it tests the rule's result, not the decision.

## Inherited from bc-template

Made while building the template, 2026-10-19 to 2026-10-21.

1. Lockfile tool: uv (0.11.32 was installed), not pip-tools. uv.lock pins every package with hashes and `uv run --frozen` uses it as is. CI installs the same uv version.
2. Resolution cut-off: `exclude-newer = "2026-10-05T00:00:00Z"` in pyproject.toml, about two weeks before the lock was made, so no package released in the last two weeks is used. This picked Pillow 12.3.0, not 13.0.0 (released 2026-10-16).
3. Template packages live in dependency groups (`tools`, `dev`), not in `[project] dependencies`, so a tool installed with pip from a git tag does not pull in Pillow or pytest.
4. Font: Pillow's embedded Aileron Regular through `ImageFont.load_default(size=...)` instead of a vendored font file. Licence CC0 1.0, recorded in NOTICE as single-source. It covers printable ASCII only, so the preview tool refuses other characters.
5. The social preview check compares decoded pixels, not PNG bytes, because PNG compression can differ between builds of zlib while the pixels do not.
6. The committed social preview sits at `.github/social-preview.png`, the one image path ship-check allows.
7. `make claims` writes claim markers and then lints numbers; `make verify` runs the claims check only. Markers inside code spans and code blocks are documentation, not markers. docs/inputs/ is not scanned by the claims or examples tools, because it holds copies of other repos' docs.
8. `--lint-numbers` also skips console example blocks (their output is checked by `make examples`) and docs/DATA_DICTIONARY.md (generated from schemas). Dates such as 2026-10-19 are reported, since a date is a claim too.
9. caveats.txt sits at the repo root. A caveat marker found in the docs but not listed there is a warning, not a failure.
10. Console examples: `exit=N` applies to the last command of a block; earlier commands must exit 0. stdout and stderr are compared together. The runner also enforces the "do not modify tracked files" rule by comparing `git diff` before and after.
11. Schema validation requires every schema to declare Draft 2020-12 and a `schema_version` property, and YAML timestamps are read as strings so YAML and JSON behave the same. A MAP.yml pattern that matches no files is a warning, so empty-but-valid outputs do not fail.
12. The data dictionary also requires a top-level `title` and `description` on each schema, and walks nested objects, array items, `$defs`, `anyOf` and `oneOf`.
13. stable_json writes two-space indented JSON with `", "` and `": "` separators (compact separators for JSONL), floats in Python's shortest round-trip form, -0.0 as 0.0, and refuses NaN and Infinity.
14. polite_http retries only network errors and HTTP 5xx; any other 4xx fails at once without retry, and 403 and 429 raise StopFetching. The duplicate-URL guard counts a URL as fetched even when the fetch fails, so a caller cannot loop on it.
15. gh_issue uses the REST API through urllib, not the `gh` CLI, so it needs nothing but Python and GITHUB_TOKEN. It lists issues with `state=all` and ignores labels when searching, so removing a label never causes a duplicate. A closed issue with the same key is reopened rather than duplicated. It sends `Accept: application/vnd.github+json` and no API version header, so the API default version applies.
16. gh_issue tests use hand-written issue lists (`SYNTHETIC_issues.json`) in the shape of the REST API response, not recorded responses: the GitHub REST API answered HTTP 403 from this sandbox for repositories not attached to the session.
17. site_offline_check flags every absolute URL string in JavaScript, not only those passed to fetch and similar calls, because a string can reach `img.src` or similar. Namespace URIs go in the allow-list. `<link>` tags whose rel is only canonical, alternate, author, license or me are not loads and are allowed.
18. Keepalive measures the committer date of the newest commit, commits only when it is strictly more than 45 days old, and the workflow pushes. It commits as `github-actions[bot]` with the address shown in the actions/checkout README at the pinned commit.
19. ship-check allows two commit author addresses: Andrew's noreply address from CLAUDE.md and the GitHub Actions bot address, because the keepalive and "commit only when output changed" pipelines commit as the bot. This is wider than "only the noreply address in CLAUDE.md"; tools/ship_check.toml is the one place to narrow it.
20. ship-check limits: data files up to 256 KB outside folders named fixtures, samples or data (any depth). Its files are tracked files plus untracked files that are not ignored. It fails outside a git checkout, since commit authors cannot be checked there. It also checks that CITATION.cff matches project.json, so a renamed repo cannot keep the template's citation.
21. Demo files outside `template_demo/` (one schema, one claim producer, one doc page) all carry template_demo in their names, so ship-check catches any that M1 forgets.
22. Every listed doc in docs/ starts as a skeleton, including TAKEDOWN.md, which already holds real text and only needs review. Exceptions: docs/DATA_DICTIONARY.md is generated and has no marker, and docs/PROGRESS.md has the marker on its second line because CLAUDE.md section 0 requires its first line to be `Status: ...`.
23. CI does not use actions/setup-node. `make test` runs `node --test` when node is on PATH, skips it with a note when node is missing and no JavaScript tests exist, and fails when JavaScript tests exist without node.
24. The keepalive workflow pushes to `GITHUB_REF`, which for a scheduled run is the default branch per the GitHub docs. The schedule event has no webhook payload, so `github.event.repository` is not used.
25. The issue form's region dropdown lists only the suite's region codes (en, jp, kr, tw) and "not sure", without naming countries, so it states no game fact.
26. The two tests that run ship-check on a copy of the real template (fails untouched, passes once finished) run only while TEMPLATE_README.md exists, that is, only in bc-template. In a tool repo they skip, so placeholder or skeleton rules do not fail `make verify` in the middle of Stage 2; the repo meets ship-check for real at M4. The start-a-repo commands in TEMPLATE_README.md were tested end to end on 2026-10-21 in a scratch folder: `make verify` passed in the new repo, with these two tests skipped.
