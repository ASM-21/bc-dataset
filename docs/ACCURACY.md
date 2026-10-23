# Accuracy

How far each output of this dataset can be trusted (CLAUDE.md A3). The full per-column list, with sources, is `registry/columns.yml` and the `_columns` table; docs/DATA_DICTIONARY.md shows each column's labels.

## What the labels mean

Verification (suite label):
- **verified-in-game**: matches a person's in-game observation stored as a file in tests/golden/.
- **cross-checked**: two independent sources agree. Only the sources listed under `verification_rule` in registry/columns.yml count: BCU (read for understanding) and battlecatsinfo's value-by-value agreement. nyanko is cited but does not count (decision D-29). See the caveat in README.md.
- **single-source**: one source only, or a rule derived for this dataset.
- **unverified**: plausible, no source. Never published.

Basis:
- **source**: read directly from a raw file (transform raw or flag).
- **derived**: computed by a fixed rule from sources (x2, div4, keys, form_count, first_seen_version).
- **modeled**: forecast or heuristic. Nothing in this dataset is modeled.

Registry status (spec label): **confirmed** needs two sources and a recorded wiki sample check; everything else is **single-source**. No column is confirmed yet.

## Status table

Counts over all <!-- claim:column-count -->120<!-- /claim --> columns and <!-- claim:ability-count -->47<!-- /claim --> abilities: verified-in-game <!-- claim:verification-verified-in-game -->0<!-- /claim -->, cross-checked <!-- claim:verification-cross-checked -->28<!-- /claim -->, single-source <!-- claim:verification-single-source -->139<!-- /claim -->, unverified <!-- claim:verification-unverified -->0<!-- /claim -->.

| Column group | Table | Verification | Basis | Numeric check against battlecatsinfo (EN 14.7.0) |
|---|---|---|---|---|
| hp, knockbacks, speed, attack_1_damage, range, foreswing_frames | unit_form_stats | cross-checked | source | <!-- claim:xcheck-range-en-unit_form_stats -->99.9% to 100.0%<!-- /claim --> of unit forms (all stat columns) |
| time_between_attacks_frames, recharge_frames | unit_form_stats | cross-checked | derived (raw x2) | included above |
| cost_eoc1_raw | unit_form_stats | cross-checked (raw value) | source | included above; in-game cost UNKNOWN (OQ-3) |
| attack_2/3_damage, attack_2/3_foreswing_frames, area_attack, long_distance_start, long_distance_width | unit_form_stats | cross-checked | source | damage and foreswing included above; area and long distance not compared |
| targets_* | unit_form_stats | single-source (meaning) | source | not compared (OQ-19) |
| all abilities | unit_form_abilities | cross-checked | source, distances derived (div4) | not compared |
| rarity_code, max_level, max_plus_level | units | cross-checked | source | rarity <!-- claim:xcheck-en-units-rarity_code -->830 of 830<!-- /claim -->, max level <!-- claim:xcheck-en-units-max_level -->830 of 830<!-- /claim -->, plus level <!-- claim:xcheck-en-units-max_plus_level -->800 of 830<!-- /claim --> |
| growth_pct_* | units | cross-checked | source | not compared (battlecatsinfo stores a curve index, not values) |
| form_count, unit_forms rows | units, unit_forms | single-source | derived (rule in docs/ID_SCHEME.md) | <!-- claim:xcheck-en-units-form_count -->810 of 830<!-- /claim --> units |
| enemy stats | enemy_stats | cross-checked | source, tba derived (x2) | <!-- claim:xcheck-range-en-enemy_stats -->100.0%<!-- /claim --> of enemies |
| trait_* | enemies | cross-checked | source | not compared |
| name | names | cross-checked | source | JP unit form names <!-- claim:xcheck-jp-names-unit_form_name -->1,878 of 1,881<!-- /claim -->; TW <!-- claim:xcheck-range-tw-names -->99.6% to 100.0%<!-- /claim --> |
| unit_id, form, enemy_id | all | cross-checked | derived | values line up with battlecatsinfo under these IDs |
| region, game_version, lang, entity_type, form_label, first_seen_version | all | single-source | derived | n/a |

Every column group with a numeric check agrees on almost every row. The largest gaps are plus-level caps and form counts, where battlecatsinfo's newer game version is the likely cause (OQ-11, not verified).

## Completeness

- **units**: one row per `unitNNN.csv` file in the region's DataLocal folder. The build checks that file numbers run without gaps from 001 and that unitbuy.csv and unitlevel.csv have a row for each.
- **unit_forms, unit_form_stats**: the forms listed by the form_count rule. Raw rows beyond it are not published.
- **enemies, enemy_stats**: one row per row of t_unit.csv after its 2 header lines.
- <!-- caveat:unnamed-rows -->**Rows are not proof that a unit or enemy is in the game.** A raw file row can belong to a unit or enemy that is not in that region's game yet, or be a placeholder. Such rows have stats but usually no row in `names`; one EN unit, for example, repeats the Cat's stats (see the unit_id check in docs/HUMAN_VERIFICATION.md). Join on `names` if you only want named units and enemies. Counts of unnamed rows per region are in docs/AUDIT.md.
- **names**: every non-empty name for a listed form or an existing enemy, in the region's main language. Names for enemy rows that have no stats row are dropped.
- **unit_form_abilities**: only the abilities in the registry's list. Abilities that only one source maps are not published (D-17).

## Unverified items

None is published. Items that could not be sourced are listed in docs/OPEN_QUESTIONS.md, among them attack frequency and animation length (OQ-15), English rarity names (OQ-16) and stage IDs (OQ-7).

## Known limits

<!-- caveat:cost-not-in-game -->`cost_eoc1_raw` is the stored cost before the chapter multiplier, not necessarily the cost shown in battle (OQ-3).

<!-- caveat:no-attack-frequency -->Attack frequency and attack animation length are not published, because the source data has no animation files (OQ-15). `time_between_attacks_frames` is only one part of the attack cycle.

<!-- caveat:first-seen-history -->`first_seen_version` starts at this dataset's first build, so every ID in that build shows the build's version. It is not the version that added the unit or enemy to the game.

Other limits: values are base values (level 1, 100% magnification); the data is from the stale GitHub copy of BCData; no wiki sample check has been recorded; the 5-record self-check in docs/SELF_CHECK.md is not an audit.
