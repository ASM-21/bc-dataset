# How columns were confirmed

Every published column has an entry in `registry/columns.yml`. This page explains how an entry gets its sources and its two labels.

## The steps

1. **Find the raw index in two independent readers.** Battle Cats Ultimate (BCU, `BCU_java_util_common` at commit 8920447e) and the nyanko data crate (Battle-Cats-Complete at commit 9597acbc) both parse the decrypted game files. For each column, the registry quotes the line in each that reads the raw index, with a link to that line at the pinned commit. Both codebases were read to learn the formats; nothing was copied. nyanko is cited to help understanding only and does not count toward `cross-checked`: its own docs say parts of it were derived from the game, and a code comment mentions the decompilation (decision D-29).
2. **Compare values with battlecatsinfo, as a consistency check.** battlecatsinfo (MIT; 中文網 in Chinese) publishes its own interpreted tables, built by an extractor that is not public. Its main developer wrote on [issue 50](https://github.com/battlecatsinfo/battlecatsinfo.github.io/issues/50) (2026-11-05): "In the early stages of this project, most of the formulas were indeed referenced from the Battle Cats Ulimate project, but we also ensured the reliability of our data through in-game verification. [...] However, not all of our data are 100% verified." So its agreement with BCU is two readings of one origin and does not count toward `cross-checked` (decision D-53). The comparison stays because it still catches reading errors: a wrong index, scale or file layout shows up as disagreement. `bc-dataset crosscheck` compares this dataset with them value by value. The result is in `registry/checks/battlecatsinfo_crosscheck.yml`; the stage tables and stage names are compared with its `stage.tsv` in `registry/checks/battlecatsinfo_stage_crosscheck.yml`. The raw stage files carry Japanese comment headers that name most fields; the registry cites them as supporting evidence, but they do not count toward a label. battlecatsinfo is built from JP 15.7.1 and TW 15.5, while these tables are EN, KR and TW <!-- claim:version-en -->16.0.0<!-- /claim --> and JP <!-- claim:version-jp -->16.1.0<!-- /claim -->, so a few mismatches are regional or version differences; docs/DECISIONS.md D-67 explains each one.
3. **Sample against the wiki.** The spec asks for at least 10 units and 10 enemies to match the Miraheze wiki before a column is `confirmed`. The wiki is blocked from the build environment, so this is a human step (docs/HUMAN_VERIFICATION.md). The first sample was recorded on 2026-11-06 (10 units, 10 enemies, 5 stages, EN; one page revision link per row in `registry/checks/wiki_sample_*.csv`; no value differs). It was compared with the EN 14.7.0 tables of that time and stays as recorded; it has not been repeated on EN <!-- claim:version-en -->16.0.0<!-- /claim --> (D-68). The wiki sample counts as a second source (`wiki_sample`, D-54): a column whose sheet passes its rule (every row matches; for stage spawn columns the rule in D-55) cites it and becomes `cross-checked*`, since the wiki has not been shown to be independent of BCU (D-41). Its status stays `single-source`: `confirmed` needs two independent sources, and that independence is not shown. `tests/test_wiki_sample.py` checks that `wiki_sample` is cited exactly where a sheet passes.

## The two labels

| Field | Values | Rule |
|---|---|---|
| `verification` (suite label, CLAUDE.md A3) | verified-in-game, cross-checked, single-source, unverified (shown as cross-checked\* while `independence_unproven` is true, D-41) | cross-checked when at least two sources from the recorded list `verification_rule.independent_sources` support it (today BCU and the recorded wiki sample; battlecatsinfo is under `consistency_checks`, D-53); single-source when only one source supports the meaning or the column is a derived rule; verified-in-game only with a golden case in tests/golden/ |
| `independence_unproven` (D-41) | true, false | true for a cross-checked entry until one of its counted sources is listed under `verification_rule.independence_confirmed` or the column is confirmed by a wiki check; every cross-checked entry today is true (the wiki's independence from BCU is not shown), so people read it as cross-checked\* |
| `status` (spec label) | confirmed, single-source | confirmed only when two sources agree and the wiki sample check is recorded; otherwise single-source |

`unknown` columns are never published (decision D-4). They are listed by raw index under `not_published` in the registry.

## Current numbers

- Columns in the registry: <!-- claim:column-count -->201<!-- /claim -->, plus <!-- claim:ability-count -->47<!-- /claim --> abilities.
- Registry status confirmed: <!-- claim:status-confirmed -->0<!-- /claim -->; single-source: <!-- claim:status-single-source -->283<!-- /claim -->.

Agreement with battlecatsinfo for EN <!-- claim:xcheck-version-en -->15.6.1<!-- /claim --> (registry/checks/battlecatsinfo_crosscheck.yml):

| Column | Unit forms agreeing |
|---|---|
| hp | <!-- claim:xcheck-en-unit_form_stats-hp -->2,155 of 2,155<!-- /claim --> |
| attack_1_damage | <!-- claim:xcheck-en-unit_form_stats-attack_1_damage -->2,155 of 2,155<!-- /claim --> |
| time_between_attacks_frames | <!-- claim:xcheck-en-unit_form_stats-time_between_attacks_frames -->2,155 of 2,155<!-- /claim --> |
| foreswing_frames | <!-- claim:xcheck-en-unit_form_stats-foreswing_frames -->2,155 of 2,155<!-- /claim --> |
| range | <!-- claim:xcheck-en-unit_form_stats-range -->2,155 of 2,155<!-- /claim --> |
| speed | <!-- claim:xcheck-en-unit_form_stats-speed -->2,155 of 2,155<!-- /claim --> |
| cost_eoc1_raw | <!-- claim:xcheck-en-unit_form_stats-cost_eoc1_raw -->2,155 of 2,155<!-- /claim --> |
| recharge_frames | <!-- claim:xcheck-en-unit_form_stats-recharge_frames -->2,155 of 2,155<!-- /claim --> |

| Column | Enemies agreeing |
|---|---|
| hp | <!-- claim:xcheck-en-enemy_stats-hp -->788 of 788<!-- /claim --> |
| attack_1_damage | <!-- claim:xcheck-en-enemy_stats-attack_1_damage -->788 of 788<!-- /claim --> |
| range | <!-- claim:xcheck-en-enemy_stats-range -->788 of 788<!-- /claim --> |
| money_drop_raw | <!-- claim:xcheck-en-enemy_stats-money_drop_raw -->788 of 788<!-- /claim --> |

| Column | Units agreeing |
|---|---|
| rarity_code | <!-- claim:xcheck-en-units-rarity_code -->874 of 874<!-- /claim --> |
| max_level | <!-- claim:xcheck-en-units-max_level -->874 of 874<!-- /claim --> |
| max_plus_level | <!-- claim:xcheck-en-units-max_plus_level -->866 of 874<!-- /claim --> |
| form_count | <!-- claim:xcheck-en-units-form_count -->867 of 874<!-- /claim --> |

Names (JP names compared with battlecatsinfo's JP names): unit forms <!-- claim:xcheck-jp-names-unit_form_name -->1,946 of 1,955<!-- /claim -->, enemies <!-- claim:xcheck-jp-names-enemy_name -->617 of 617<!-- /claim -->.

Unit abilities have no numeric cross-check yet: battlecatsinfo's ability format was learned from its display code only in the second increment, for enemies.

Second increment (schema 1.3.0), compared on JP 15.0.0 then and on JP <!-- claim:xcheck-version-jp -->15.7.2<!-- /claim --> now, against battlecatsinfo at 4baf8c1b (the figures are today's):
- Enemy abilities: battlecatsinfo's enemy.tsv lists each enemy's abilities as numbered entries with parameters, and immunities as a bit mask. The number and parameter order of each ability were learned from its display code (template/js/unit.mjs) and listed in src/bc_dataset/crosscheck.py. Presence agrees on <!-- claim:enemyab-jp-presence-range -->100.0%<!-- /claim --> of <!-- claim:enemyab-jp-presence-compared -->792<!-- /claim --> enemies for every ability and immunity, and parameters on <!-- claim:enemyab-jp-parameters-range -->100.0%<!-- /claim --> of <!-- claim:enemyab-jp-parameters-compared -->591<!-- /claim --> ability rows. `star_code`: <!-- claim:starcode-jp -->792 of 792<!-- /claim -->.
- Stage restrictions: each linked map's rules, in file order, against battlecatsinfo's map.tsv `limit` list: <!-- claim:rules-jp-range -->100.0%<!-- /claim --> per column on <!-- claim:rules-jp-compared -->306<!-- /claim --> rules. Unit groups against its stage_scheme.json: type <!-- claim:groups-jp-type -->9 of 9<!-- /claim -->, members <!-- claim:groups-jp-members -->9 of 9<!-- /claim -->.
- Star levels: against map.tsv `stars`: <!-- claim:mapstars-jp-range -->100.0%<!-- /claim --> per column on <!-- claim:mapstars-jp-compared -->1,143<!-- /claim --> maps. BCU's index for these is from its commit c84cc611, because BCU at 8920447e reads a newer Map_option.csv layout (D-45).
- Family to map-number link: single-source, from the rule in docs/ID_SCHEME.md applied to battlecatsinfo's map rows (`map_links`); the same <!-- claim:links-jp-count -->10<!-- /claim --> links hold in all four regions (RND joined on the live data, D-67).

## What a test checks

- `tests/test_stage_options.py`: the second increment's tables on the fixtures, a swapped pair of restriction cost columns is caught, a rule for a missing stage or an unknown group type stops the build, the key gates catch broken links, registry/stage_families.yml agrees with the committed `map_links`, and every cross-checked\* enemy ability, restriction and star column has at least 99% agreement in the committed check files.
- `tests/test_registry.py`: every column has a source, no raw index is read twice, published indices are not in `not_published`, column names carry their unit, schemas are current.
- `tests/test_build_fixtures.py::test_mislabelled_registry_is_caught`: a copy of the registry with `hp` pointed at the wrong index produces a value the fixture expectations reject.
- `tests/test_build_fixtures.py::test_unpublished_raw_values_never_leak`: a marker value placed in unpublished raw indices of the fixture never reaches any output.
