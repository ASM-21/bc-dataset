# Accuracy

How far each output of this dataset can be trusted (CLAUDE.md A3). The full per-column list, with sources, is `registry/columns.yml` and the `_columns` table; docs/DATA_DICTIONARY.md shows each column's labels.

## What the labels mean

Verification (suite label):
- **verified-in-game**: matches a person's in-game observation stored as a file in tests/golden/.
- **cross-checked\**: two independent sources agree, and their independence has been shown. None yet.
- **cross-checked\***: two counted sources agree, but it has not been shown that they worked independently of each other (Andrew, 2026-10-31, D-41). Today these are the <!-- claim:verification-cross-checked-star -->20<!-- /claim --> columns where BCU's reading and the recorded wiki sample agree (D-54): the wiki has not been shown to be independent of BCU, so they carry the asterisk. Only the sources listed under `verification_rule.independent_sources` in registry/columns.yml count, and today those are BCU and the wiki sample: nyanko does not count (D-29), and battlecatsinfo does not count since its main developer said its formulas were mostly referenced from BCU (D-53, [issue 50](https://github.com/battlecatsinfo/battlecatsinfo.github.io/issues/50)). See the caveat in README.md.
- **single-source**: one counted source only, or a rule derived for this dataset. Where the table below shows a battlecatsinfo agreement figure, that is a consistency check: it catches reading errors (a wrong index or scale would show as disagreement), but it is not a second source.
- **unverified**: plausible, no source. Never published.

Basis:
- **source**: read directly from a raw file (transform raw or flag).
- **derived**: computed by a fixed rule from sources (x2, div4, minus2, zero_null, star_level, keys, form_count, first_seen_version, the stage swap and enemy-base rules, the map-number link).
- **modeled**: forecast or heuristic. Nothing in this dataset is modeled.

Registry status (spec label): **confirmed** needs two independent sources and a recorded wiki sample check; everything else is **single-source**. No column is confirmed yet. The wiki sample is now recorded for 20 columns, but the spec's second requirement is not met: no second source has been shown to be independent of BCU (the wiki's values may come from the same reading of the game files). So those columns are `cross-checked*` in the suite label and stay `single-source` in status. They become confirmed only when a second source's independence is shown.

### Wiki sample (2026-11-06)

HUMAN_VERIFICATION steps 1, 2 and 4 were done on 2026-11-06 by the orchestrator (the AI session that coordinates this suite's build; docs/HUMAN_VERIFICATION.md) through Andrew's Chrome (read-only, page revisions recorded per row in registry/checks/wiki_sample_*.csv). Units: <!-- claim:wiki-units-match -->180<!-- /claim --> of <!-- claim:wiki-units-rows -->180<!-- /claim --> values match (10 units, 2 forms each, 9 columns). Enemies: <!-- claim:wiki-enemies-match -->71<!-- /claim --> of <!-- claim:wiki-enemies-rows -->80<!-- /claim --> match and <!-- claim:wiki-enemies-not-shown -->9<!-- /claim --> are not shown (the wiki shows no cooldown for enemies whose `time_between_attacks_frames` is 0, so that column stays single-source). Stage spawn lines: <!-- claim:wiki-stages-match -->107<!-- /claim --> of <!-- claim:wiki-stages-rows -->125<!-- /claim --> match and <!-- claim:wiki-stages-not-shown -->18<!-- /claim --> are not shown. No value differs (<!-- claim:wiki-units-differs -->0<!-- /claim -->, <!-- claim:wiki-enemies-differs -->0<!-- /claim -->, <!-- claim:wiki-stages-differs -->0<!-- /claim -->). The sample was compared with the EN 14.7.0 tables, the build of that time, using the page revisions of that day; every sampled value matched. It stays as recorded: it has not been repeated on the current EN <!-- claim:version-en -->16.0.0<!-- /claim --> tables, so the labels below rest on that 14.7.0 comparison (D-68).

Columns made cross-checked\* by the sample: <!-- claim:wiki-labelled-unit_form_stats -->9<!-- /claim --> in `unit_form_stats` (hp, knockbacks, speed, attack_1_damage, time_between_attacks_frames, range, cost_eoc1_raw, recharge_frames, foreswing_frames), <!-- claim:wiki-labelled-enemy_stats -->7<!-- /claim --> in `enemy_stats` (hp, knockbacks, speed, attack_1_damage, range, money_drop_raw, foreswing_frames) and <!-- claim:wiki-labelled-stage_spawns -->4<!-- /claim --> in `stage_spawns` (spawn_count, magnification_hp_pct, base_hp_trigger, boss_code) under the rule in D-55, which Andrew confirmed on 2026-11-11. `stage_spawns.first_spawn_frames` (<!-- claim:wiki-stages-first_spawn_frames-match -->20<!-- /claim --> match, <!-- claim:wiki-stages-first_spawn_frames-not-shown -->5<!-- /claim --> not shown) stays single-source, because one not-shown line is the open question OQ-8. Outside the sheets, `enemy_base_hp` matched for the five stages and the ten Year of the Tiger levels, and `stage_width` for Deep Sea Dying; these are not labels.

## Status table

Counts over all <!-- claim:column-count -->201<!-- /claim --> columns, <!-- claim:ability-count -->47<!-- /claim --> unit abilities and <!-- claim:enemy-ability-count -->35<!-- /claim --> enemy abilities: verified-in-game <!-- claim:verification-verified-in-game -->0<!-- /claim -->, cross-checked <!-- claim:verification-cross-checked -->0<!-- /claim -->, cross-checked\* <!-- claim:verification-cross-checked-star -->20<!-- /claim -->, single-source <!-- claim:verification-single-source -->263<!-- /claim -->, unverified <!-- claim:verification-unverified -->0<!-- /claim -->.

| Column group | Table | Verification | Basis | Consistency check against battlecatsinfo |
|---|---|---|---|---|
| hp, knockbacks, speed, attack_1_damage, range, foreswing_frames, attack_2/3_damage, attack_2/3_foreswing_frames | unit_form_stats | cross-checked\* (the first six: wiki sample); single-source (attack 2 and 3 columns) | source | EN <!-- claim:xcheck-version-en -->15.6.1<!-- /claim -->: <!-- claim:xcheck-range-en-unit_form_stats -->100.0%<!-- /claim --> of unit forms (all compared stat columns) |
| time_between_attacks_frames, recharge_frames | unit_form_stats | cross-checked\* (wiki sample; the wiki's Attack CD is time_between_attacks_frames minus 1) | derived (raw x2) | included above |
| cost_eoc1_raw | unit_form_stats | cross-checked\* (raw value; wiki sample, the chapter-1 cost) | source | included above; in-game cost UNKNOWN (OQ-3) |
| area_attack, long_distance_start, long_distance_width | unit_form_stats, enemy_stats | single-source | source | not compared |
| targets_* | unit_form_stats | single-source | source | not compared (OQ-19) |
| all abilities and their parameter columns | unit_form_abilities | single-source | source, distances derived (div4) | not compared |
| rarity_code, max_level, max_plus_level | units | single-source | source | EN: rarity <!-- claim:xcheck-en-units-rarity_code -->874 of 874<!-- /claim -->, max level <!-- claim:xcheck-en-units-max_level -->874 of 874<!-- /claim -->, plus level <!-- claim:xcheck-en-units-max_plus_level -->866 of 874<!-- /claim --> |
| rarity_label | units | single-source (strings from the game's English text) | derived (one label per rarity_code, D-81) | not compared; which word the game shows where is open (OQ-16) |
| growth_pct_* | units | single-source | source | not compared (battlecatsinfo stores a curve index, not values) |
| form_count, unit_forms rows | units, unit_forms | single-source (the picture book count, read as the form count by BCSFE; wiki cases in registry/checks/wiki_form_counts.csv, D-60) | derived (rule in docs/ID_SCHEME.md) | EN: <!-- claim:xcheck-en-units-form_count -->867 of 874<!-- /claim --> units |
| hp, knockbacks, speed, attack_1_damage, time_between_attacks_frames, range, money_drop_raw, foreswing_frames, attack_2/3_damage, attack_2/3_foreswing_frames | enemy_stats | cross-checked\* (hp, knockbacks, speed, attack_1_damage, range, money_drop_raw, foreswing_frames: wiki sample); single-source (the others) | source, tba derived (x2) | EN: <!-- claim:xcheck-range-en-enemy_stats -->100.0%<!-- /claim --> of enemies |
| trait_* | enemies | single-source | source | not compared |
| name (units, enemies, stages) | names | single-source | source | JP unit form names <!-- claim:xcheck-jp-names-unit_form_name -->1,946 of 1,955<!-- /claim -->; TW <!-- claim:xcheck-range-tw-names -->99.5% to 100.0%<!-- /claim -->; JP stage names <!-- claim:stagecheck-range-jp-stage_names -->99.3%<!-- /claim --> (most differences are spaces around names; the rest differ in wording, likely renamed in the newer version, not verified) |
| stage_id, stage_family, map_index, stage_index | stages | single-source | derived (file name) | stage pairing per family: `family_pairing` in the stage check file |
| stage_width, enemy_base_hp, max_enemies, enemy_base_enemy_id | stages | single-source | source, base enemy derived (minus 2) | JP <!-- claim:stagecheck-version-jp -->15.7.2<!-- /claim -->: <!-- claim:stagecheck-range-jp-stages -->99.5% to 99.6%<!-- /claim --> of <!-- claim:stagecheck-jp-stages_paired -->5,501<!-- /claim --> paired stages |
| time_limit_min | stages | single-source | source | not published by battlecatsinfo |
| enemy_id | stage_spawns | single-source | derived (raw minus 2) | JP <!-- claim:stagecheck-version-jp -->15.7.2<!-- /claim -->: <!-- claim:stagecheck-jp-equal_lists -->5,473<!-- /claim --> of <!-- claim:stagecheck-jp-stages_paired -->5,501<!-- /claim --> paired stages have the same enemy list, line by line (EN <!-- claim:stagecheck-en-equal_lists -->5,461<!-- /claim --> of <!-- claim:stagecheck-en-stages_paired -->5,465<!-- /claim -->). The per-line figure is 100% by construction and is not evidence |
| spawn_count, first_spawn_frames, respawn_min/max_frames, base_hp_trigger, boss_code, magnification_hp_pct, magnification_atk_pct, cat_deaths_trigger, is_enemy_base | stage_spawns | cross-checked\* (spawn_count, magnification_hp_pct, base_hp_trigger, boss_code: wiki sample, D-55); single-source (the others) | source; times x2, enemy_id minus 2, trigger and magnifications derived (swap rule) | JP <!-- claim:stagecheck-version-jp -->15.7.2<!-- /claim -->: <!-- claim:stagecheck-range-jp-stage_spawns -->100.0%<!-- /claim --> per column (rounded) on <!-- claim:stagecheck-jp-lines -->54,062<!-- /claim --> spawn lines |
| first_spawn_after_trigger | stage_spawns | single-source | source (flag) | battlecatsinfo shows the sign only; meaning from BCU |
| layer_front, layer_back | stage_spawns | single-source | source | not published by battlecatsinfo |
| unit_id | all unit tables | single-source | derived | values line up with battlecatsinfo under these IDs |
| form, enemy_id (keys), stage_id in names | unit, enemy and names tables | single-source | derived | BCU only among counted sources |
| region, game_version, lang, entity_type, form_label, first_seen_version | all | single-source | derived | n/a |
| all 35 enemy abilities and immunities (`ability` values) and their parameter columns | enemy_abilities | single-source (each ability) | source, distances derived (div4) | JP <!-- claim:xcheck-version-jp -->15.7.2<!-- /claim -->: presence <!-- claim:enemyab-jp-presence-range -->100.0%<!-- /claim --> per ability on <!-- claim:enemyab-jp-presence-compared -->792<!-- /claim --> enemies; parameters <!-- claim:enemyab-jp-parameters-range -->100.0%<!-- /claim --> per ability on <!-- claim:enemyab-jp-parameters-compared -->591<!-- /claim --> ability rows (EN presence <!-- claim:enemyab-en-presence-range -->100.0%<!-- /claim -->, parameters <!-- claim:enemyab-en-parameters-range -->100.0%<!-- /claim -->) |
| star_code | enemies | single-source | source | JP: <!-- claim:starcode-jp -->792 of 792<!-- /claim --> enemies; EN <!-- claim:starcode-en -->788 of 788<!-- /claim --> |
| star_count, star_1_magnification_pct to star_4_magnification_pct | stage_maps | single-source (value and map link) | source (empty above star_count) | JP: <!-- claim:mapstars-jp-range -->100.0%<!-- /claim --> per column on <!-- claim:mapstars-jp-compared -->1,143<!-- /claim --> maps |
| star_level, applies_to_whole_map, rarity_mask, deploy_limit, first_row_only, cost_min, cost_max, unit_group_id | stage_restrictions | single-source (value and stage_id link) | derived (raw 0 becomes empty; star level counted from 1) | JP: <!-- claim:rules-jp-range -->100.0%<!-- /claim --> per column on <!-- claim:rules-jp-compared -->306<!-- /claim --> rules of <!-- claim:rules-jp-maps -->278<!-- /claim --> maps (EN <!-- claim:rules-en-range -->100.0%<!-- /claim -->) |
| stage_id, rule_index | stage_restrictions | single-source | derived (map-number link, D-44) | link evidence: `map_links` in the stage check file |
| unit_group_id, list_type; unit_group_id, unit_id | unit_groups, unit_group_members | single-source | source; list type derived (0 allow, 2 deny) | JP: type <!-- claim:groups-jp-type -->9 of 9<!-- /claim --> groups, members <!-- claim:groups-jp-members -->9 of 9<!-- /claim --> (the other group has one more unit in battlecatsinfo's newer data) |
| stage_family, map_index | stage_maps | single-source (they place a star list on a family's map through the map-number link, D-44; audit 3, A3-M1) | derived | link evidence: `map_links` in the stage check file |
| label_en, label_ja | stage_families | single-source | derived (battlecatsinfo's category names, D-49) | the label is battlecatsinfo's own; not compared |

Every column group with a consistency check agrees on almost every row. The comparison is of EN, KR and TW <!-- claim:xcheck-version-en -->15.6.1<!-- /claim --> and JP <!-- claim:xcheck-version-jp -->15.7.2<!-- /claim --> with battlecatsinfo's tables, which are built from JP 15.7.1 and TW 15.5. The largest gaps are plus-level caps, form counts, names and a few stages; docs/DECISIONS.md D-67 explains every item below 100% as a regional or version difference, or as battlecatsinfo's own name fallbacks and spacing, and none was traced to a reading error. Stage spawn lines are compared only for stages whose enemy lists match; <!-- claim:stagecheck-jp-stages_with_different_enemy_lists -->28<!-- /claim --> JP stages have different enemy lists and are counted, not compared line by line.

## Completeness

- **units**: one row per `unitNNN.csv` file in the region's DataLocal folder. The build checks that file numbers run without gaps from 001 and that unitbuy.csv and unitlevel.csv have a row for each.
- **unit_forms, unit_form_stats**: the forms listed by the form_count rule. Raw rows beyond it are not published.
- **enemies, enemy_stats**: one row per row of t_unit.csv after its 2 header lines.
- <!-- caveat:unnamed-rows -->**Rows are not proof that a unit or enemy is in the game.** A raw file row can belong to a unit or enemy that is not in that region's game yet, or be a placeholder. Such rows have stats but usually no row in `names`. Unit files that only repeat the Cat's values and have no name in the region are left out as placeholders (rule in docs/ID_SCHEME.md, D-61); other unnamed rows stay. Join on `names` if you only want named units and enemies. Counts of unnamed rows per region are in the table below.
- <!-- caveat:unnamed-stage-rows -->**Stage rows without a name.** The same holds for stages: a stage file can have no name in the region's StageName file, for example the Underground Labyrinth files `L-000-100` to `L-000-112` (real stages: the wiki's Underground Labyrinth page, revision 510178, lists 113 possible stages of which each event uses 100) and collaboration maps that the region has not run. Such stages have full `stages` and `stage_spawns` rows but no `names` row. No source in reach says where their names live, so none were added. Rows without a name, per region (from `data/state/<region>/summary.json`):

  | Table | en | jp | kr | tw |
  |---|---|---|---|---|
  | units | <!-- claim:unnamed-en-units -->123<!-- /claim --> | <!-- claim:unnamed-jp-units -->31<!-- /claim --> | <!-- claim:unnamed-kr-units -->108<!-- /claim --> | <!-- claim:unnamed-tw-units -->99<!-- /claim --> |
  | enemies | <!-- claim:unnamed-en-enemies -->195<!-- /claim --> | <!-- claim:unnamed-jp-enemies -->176<!-- /claim --> | <!-- claim:unnamed-kr-enemies -->196<!-- /claim --> | <!-- claim:unnamed-tw-enemies -->202<!-- /claim --> |
  | stages | <!-- claim:unnamed-en-stages -->468<!-- /claim --> | <!-- claim:unnamed-jp-stages -->140<!-- /claim --> | <!-- claim:unnamed-kr-stages -->490<!-- /claim --> | <!-- claim:unnamed-tw-stages -->444<!-- /claim --> |

- **names**: every non-empty name for a listed form or an existing enemy, in the region's main language. Names for enemy rows that have no stats row are dropped.
- **unit_form_abilities**: only the abilities in the registry's list. Abilities that only one source maps are not published (D-17).
- **stage_families**: one row per published family that has stages in the region.
- **stage_maps**: one row per map of the <!-- claim:links-jp-count -->10<!-- /claim --> linked families (<!-- claim:links-jp -->EX 4, RA 24, RB 14, RC 2, RN 0, RNA 13, RND 34, RR 11, RS 1, RSR 36<!-- /claim -->, family and game collection number) that has stage files. The other families' maps are not listed, because their link is UNKNOWN (OQ-27).
- **stage_restrictions**: every Stage_option.csv rule of a linked family's map, once per stage it applies to. In EN, <!-- claim:optionrules-en-rules_linked -->306<!-- /claim --> of <!-- claim:optionrules-en-rules -->579<!-- /claim --> rules are published this way; the other <!-- claim:optionrules-en-not_linked -->273<!-- /claim --> belong to main-chapter collections, which `stages` does not hold (per collection in `data/state/<region>/summary.json`, `stage_option_rules`).
- **unit_groups, unit_group_members**: every Charagroup.csv group of type allow or deny. Groups of another type are left out (OQ-29); the build fails if a published rule names one.
- **enemy_abilities**: only the abilities in the registry's `enemy_abilities` list.
- **stages, stage_spawns**: one `stages` row per stage file of the 18 published families, and one `stage_spawns` row per spawn line up to the file's first empty slot. Main chapter stages, the DM family and the RPR family (new in 15.6.0, OQ-32) are not included (docs/ID_SCHEME.md, "Stages").

## Unverified items

None is published. Items that could not be sourced are listed in docs/OPEN_QUESTIONS.md, among them attack frequency and animation length (OQ-15), which rarity words the game shows (OQ-16; `units.rarity_label` is a dataset label, D-81), the Cat Guide flag (OQ-23) and the game's numeric map IDs (OQ-24), the map links of <!-- claim:links-jp-unknown-count -->8<!-- /claim --> families (OQ-27), how star levels act on enemy bases and castles (OQ-28), group type 3 (OQ-29) and names for `star_code` (OQ-30).

## Known limits

<!-- caveat:cost-not-in-game -->`cost_eoc1_raw` is the stored cost before the chapter multiplier, not necessarily the cost shown in battle (OQ-3).

<!-- caveat:no-attack-frequency -->Attack frequency and attack animation length are not published, because the source data has no animation files (OQ-15). `time_between_attacks_frames` is only one part of the attack cycle.

<!-- caveat:first-seen-history -->`first_seen_version` starts at this dataset's first build, so every ID in that build shows the build's version. It is not the version that added the unit or enemy to the game.

<!-- caveat:map-link-single-source -->**Stage restrictions and star levels hang on a single-source link.** Stage_option.csv and Map_option.csv name maps by the game's own map number. Which stage family a number belongs to is known only from battlecatsinfo's tables, whose rules and star lists for that family equal the file's rows for one collection number and no other (D-44). BCU does not tie its collection numbers to the file families in its code. So `stage_restrictions.stage_id` and the map keys of `stage_maps` are single-source, like every other column (D-53).

<!-- caveat:star-application-disputed -->**Star levels: only spawn lines are described.** Both sources multiply a spawned enemy's hit point and attack magnification by the star level's percent, and the wiki shows the same on two RN maps, with the base's hit points unchanged at every crown there (D-65). The sources disagree on whether the enemy base line is multiplied, and on castle hit points elsewhere (OQ-28), so this dataset says nothing about those.

Other limits: values are base values (level 1, 100% magnification); the data is BCData on Forgejo at commit <!-- claim:source-commit -->e7e23f5<!-- /claim --> (EN, KR and TW <!-- claim:version-en -->16.0.0<!-- /claim -->, JP <!-- claim:version-jp -->16.1.0<!-- /claim -->, D-68), and a newer game version appears only after a new build passes every gate; the wiki sample covers <!-- claim:verification-cross-checked-star -->20<!-- /claim --> columns and was compared with the EN 14.7.0 tables (D-54); the 5-record self-check in docs/SELF_CHECK.md is not an audit.
