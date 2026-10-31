# How columns were confirmed

Every published column has an entry in `registry/columns.yml`. This page explains how an entry gets its sources and its two labels.

## The steps

1. **Find the raw index in two independent readers.** Battle Cats Ultimate (BCU, `BCU_java_util_common` at commit 8920447e) and the nyanko data crate (Battle-Cats-Complete at commit 9597acbc) both parse the decrypted game files. For each column, the registry quotes the line in each that reads the raw index, with a link to that line at the pinned commit. Both codebases were read to learn the formats; nothing was copied. nyanko is cited to help understanding only and does not count toward `cross-checked`: its own docs say parts of it were derived from the game, and a code comment mentions the decompilation (decision D-29).
2. **Compare values with a third, independent output.** battlecatsinfo (MIT) publishes its own interpreted tables, built by an extractor that is not public. `bc-dataset crosscheck` compares this dataset with them value by value. The result is in `registry/checks/battlecatsinfo_crosscheck.yml`; the stage tables and stage names are compared with its `stage.tsv` in `registry/checks/battlecatsinfo_stage_crosscheck.yml`. The raw stage files carry Japanese comment headers that name most fields; the registry cites them as supporting evidence, but they do not count toward a label. battlecatsinfo is built from JP 15.7.1 and TW 15.5, newer than the BCData GitHub copy, so a few mismatches are expected from balance changes.
3. **Sample against the wiki.** The spec asks for at least 10 units and 10 enemies to match the Miraheze wiki before a column is `confirmed`. The wiki could not be reached from the build environment, so this is a human step (docs/HUMAN_VERIFICATION.md). Its results go in `registry/checks/` and then the column's status changes.

## The two labels

| Field | Values | Rule |
|---|---|---|
| `verification` (suite label, CLAUDE.md A3) | verified-in-game, cross-checked, single-source, unverified (shown as cross-checked\* while `independence_unproven` is true, D-41) | cross-checked when at least two sources from the recorded list `verification_rule.independent_sources` (BCU and the battlecatsinfo value check) support it; single-source when only one source supports the meaning or the column is a derived rule; verified-in-game only with a golden case in tests/golden/ |
| `independence_unproven` (D-41) | true, false | true for a cross-checked entry until one of its counted sources is listed under `verification_rule.independence_confirmed` or the column is confirmed by a wiki check; every cross-checked entry today is true, so people read it as cross-checked\* |
| `status` (spec label) | confirmed, single-source | confirmed only when two sources agree and the wiki sample check is recorded; otherwise single-source |

`unknown` columns are never published (decision D-4). They are listed by raw index under `not_published` in the registry.

## Current numbers

- Columns in the registry: <!-- claim:column-count -->150<!-- /claim -->, plus <!-- claim:ability-count -->47<!-- /claim --> abilities.
- Registry status confirmed: <!-- claim:status-confirmed -->0<!-- /claim -->; single-source: <!-- claim:status-single-source -->197<!-- /claim -->.

Agreement with battlecatsinfo for EN 14.7.0 (registry/checks/battlecatsinfo_crosscheck.yml):

| Column | Unit forms agreeing |
|---|---|
| hp | <!-- claim:xcheck-en-unit_form_stats-hp -->2,057 of 2,059<!-- /claim --> |
| attack_1_damage | <!-- claim:xcheck-en-unit_form_stats-attack_1_damage -->2,057 of 2,059<!-- /claim --> |
| time_between_attacks_frames | <!-- claim:xcheck-en-unit_form_stats-time_between_attacks_frames -->2,057 of 2,059<!-- /claim --> |
| foreswing_frames | <!-- claim:xcheck-en-unit_form_stats-foreswing_frames -->2,057 of 2,059<!-- /claim --> |
| range | <!-- claim:xcheck-en-unit_form_stats-range -->2,057 of 2,059<!-- /claim --> |
| speed | <!-- claim:xcheck-en-unit_form_stats-speed -->2,057 of 2,059<!-- /claim --> |
| cost_eoc1_raw | <!-- claim:xcheck-en-unit_form_stats-cost_eoc1_raw -->2,057 of 2,059<!-- /claim --> |
| recharge_frames | <!-- claim:xcheck-en-unit_form_stats-recharge_frames -->2,057 of 2,059<!-- /claim --> |

| Column | Enemies agreeing |
|---|---|
| hp | <!-- claim:xcheck-en-enemy_stats-hp -->750 of 750<!-- /claim --> |
| attack_1_damage | <!-- claim:xcheck-en-enemy_stats-attack_1_damage -->750 of 750<!-- /claim --> |
| range | <!-- claim:xcheck-en-enemy_stats-range -->750 of 750<!-- /claim --> |
| money_drop_raw | <!-- claim:xcheck-en-enemy_stats-money_drop_raw -->750 of 750<!-- /claim --> |

| Column | Units agreeing |
|---|---|
| rarity_code | <!-- claim:xcheck-en-units-rarity_code -->830 of 830<!-- /claim --> |
| max_level | <!-- claim:xcheck-en-units-max_level -->830 of 830<!-- /claim --> |
| max_plus_level | <!-- claim:xcheck-en-units-max_plus_level -->800 of 830<!-- /claim --> |
| form_count | <!-- claim:xcheck-en-units-form_count -->810 of 830<!-- /claim --> |

Names (JP names compared with battlecatsinfo's JP names): unit forms <!-- claim:xcheck-jp-names-unit_form_name -->1,878 of 1,881<!-- /claim -->, enemies <!-- claim:xcheck-jp-names-enemy_name -->581 of 582<!-- /claim -->.

Abilities have no numeric cross-check: battlecatsinfo encodes abilities in a format whose meaning is not documented.

## What a test checks

- `tests/test_registry.py`: every column has a source, no raw index is read twice, published indices are not in `not_published`, column names carry their unit, schemas are current.
- `tests/test_build_fixtures.py::test_mislabelled_registry_is_caught`: a copy of the registry with `hp` pointed at the wrong index produces a value the fixture expectations reject.
- `tests/test_build_fixtures.py::test_unpublished_raw_values_never_leak`: a marker value placed in unpublished raw indices of the fixture never reaches any output.
