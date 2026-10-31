# ID scheme

The IDs and key names below are the suite contract (CLAUDE.md section 8). Other suite tools join on exactly these names. Tests enforce primary key uniqueness and foreign keys on every build (`bc-dataset validate`, gate `keys`).

Sources are cited in registry/columns.yml under each key column. "BCU" is Battle Cats Ultimate (BCU_java_util_common at 8920447e) and "nyanko" is the data crate in Battle-Cats-Complete at 9597acbc. Both were read to learn the formats; nothing was copied. Only BCU and the battlecatsinfo value check count toward `cross-checked` (decision D-29); nyanko is cited for understanding.

## Keys

| Key | Type | Rule | Status |
|---|---|---|---|
| `region` | string | `en`, `jp`, `kr` or `tw`, from the BCData folder name (for example `14.7.0en`). | single-source (BCData layout) |
| `game_version` | string | The version part of the folder name, as written, for example `14.7.0`. Compare as integer tuples. | single-source |
| `unit_id` | integer | The number in the raw file name `unitNNN.csv` minus 1. The Cat, `unit001.csv`, is `unit_id` 0. | cross-checked\*: BCU reads unit folder N as unit N and file `unit` + N + 1; battlecatsinfo's id 0 is the Cat (decision D-6) |
| `form` | integer | Row k of `unitNNN.csv` is form k: 0 normal, 1 evolved, 2 true, 3 ultra. | single-source: BCU (form i reads row i); nyanko says the same ("each row describes one form in ascending order beginning with the normal form") but does not count (D-29) |
| `enemy_id` | integer | Row k of `t_unit.csv` after its 2 header lines. | single-source: BCU skips 2 lines; nyanko `HEADER_LINES = 2` agrees but does not count (D-29). The enemy value check against battlecatsinfo (100% on 750 enemies) uses this numbering. |
| `stage_id` | string | `<family>-<map>-<stage>` from the raw file name `stage<family><map>_<stage>.csv`, with the map as 3 digits and the stage as written in the file name (2 digits, or 3 for stage numbers above 99, such as `L-000-100` for `stageL000_100.csv`), for example `RS-000-00` for `stageRS000_00.csv`. See "Stages" below. | cross-checked\*: BCU splits the file name into map and stage (MapColc.java lines 1388 to 1392); battlecatsinfo's stages with the same map and stage numbers hold the same enemy lists, family by family |
| `line_index` | integer | Position of a spawn line in its stage file, from 0, in file order. | cross-checked\*: BCU reads the lines in this order (and stores them reversed); battlecatsinfo lists them in file order |

IDs never change across versions or regions. A region that lacks an ID simply has no row for it. Regional differences are rows with a different `region` value, never different IDs.

Note for people coming from other tools: some tools number units from 1 (for example bcplanner keys the Cat as 1). This dataset is 0-based.

## Primary and foreign keys

| Table | Primary key | Foreign key |
|---|---|---|
| `units` | region, unit_id | |
| `unit_forms` | region, unit_id, form | region, unit_id -> units |
| `unit_form_stats` | region, unit_id, form | region, unit_id, form -> unit_forms |
| `unit_form_abilities` | region, unit_id, form, ability | region, unit_id, form -> unit_forms |
| `enemies` | region, enemy_id | |
| `enemy_stats` | region, enemy_id | region, enemy_id -> enemies |
| `names` | region, lang, entity_type, unit_id, form, enemy_id, stage_id | unit names -> unit_forms; enemy names -> enemies; stage names -> stages |
| `stages` | region, stage_id | |
| `stage_spawns` | region, stage_id, line_index | region, stage_id -> stages; region, enemy_id -> enemies |

`names` leaves the keys of the other entity types empty: enemy names have no `unit_id`, `form` or `stage_id`; unit names have no `enemy_id` or `stage_id`; stage names have only `stage_id`.

## Which forms are listed (`units.form_count`)

Most raw unit files hold 3 rows whether or not the unit has a true form (Stage 1, OQ-5). Publishing every row would show forms that do not exist. Neither source gives a single field for the form count: BCU counts the unit's animation folders, which BCData does not include, and nyanko takes every row. So this dataset lists forms by a derived rule:

1. Form 0 is listed when the file has a row. Form 1 is listed when it has a second row.
2. Form 2 (true) is listed when the file has a third row and either unitbuy.csv shows true form evidence (index 23 is not 0, or index 25 or 20 is not -1; both BCU and nyanko read these as true form fields) or the region's name file has a real third name (name rules in the section "Names" below).
3. Form 3 (ultra) is listed when form 2 is listed, the file has a fourth row, and either unitbuy.csv shows ultra form evidence (index 24 is not 0 or index 26 is not -1) or the region's name file has a real fourth name.

The rule agrees with battlecatsinfo's form counts on <!-- claim:xcheck-en-units-form_count -->810 of 830<!-- /claim --> EN units (registry/checks/battlecatsinfo_crosscheck.yml lists the rest). battlecatsinfo is built from a newer game version, so most disagreements look like forms added after 14.7.0, but that is not verified. Because the rule uses each region's own names, one unit can list a different number of forms in different regions; those cases are in registry/regional_differences.yml.

<!-- caveat:form-count-rule -->`form_count` is derived by the rule above, not read from one raw field. A form that exists in the game but has no evidence in unitbuy.csv and no name in the region's file would be missing, and a placeholder row with a real-looking name would be listed. The form counts need the human check in docs/HUMAN_VERIFICATION.md.

## Names

A unit form's name is the first field of its row in `Unit_Explanation<N>_<lang>.csv`. It is left out (no `names` row) when it is empty, digit-only or a placeholder, when it is the same as the previous form's name, or when it equals the previous row's first description field. The repeated-name rule is stricter than nyanko's: nyanko drops a repeated name only when the descriptions also match. Andrew kept the stricter rule on 2026-10-23 (decision D-31).

## Form labels

`unit_forms.form_label` is `normal`, `evolved`, `true` or `ultra` for forms 0 to 3. Source: nyanko's note "indexed by form (0 = Normal, 1 = Evolved, 2 = True, 3 = Ultra)"; BCU uses the folder suffixes f, c, s, u in the same order. These are plain labels, not in-game text.

## Rarity codes

`units.rarity_code` is the raw code from unitbuy.csv index 13 (BCU and nyanko agree on the index). No source in reach gives English names for the codes. battlecatsinfo's `data/units_scheme.json` (MIT, commit 4baf8c1b, line 2) lists six labels in code order, in Traditional Chinese: 基本, EX, 稀有, 激稀有, 超激稀有, 傳説稀有 (codes 0 to 5). That mapping is single-source and is not used in any table. The English names are UNKNOWN here (OQ-16).

## Ability keys

`unit_form_abilities.ability` takes one of the <!-- claim:ability-count -->47<!-- /claim --> keys in the `abilities` list of registry/columns.yml. Each key is a label chosen for this dataset, with the raw index, presence rule and sources next to it. Keys are stable: a key is never reused for a different meaning.

## Stages

`stage_id` is built from the raw stage file name and nothing else, so it needs no numbering table and does not change between versions or regions. Example: `stageRS000_00.csv` is `RS-000-00`, `stageEX012_03.csv` is `EX-012-03`. The family code is kept as written (`RS`, `RNA`, `EX`, `G` and so on). Do not join it with another tool's numeric stage IDs: battlecatsinfo, for example, numbers its categories differently, so the same number means a different stage there.

Published families (<!-- claim:stagecheck-family-count -->18<!-- /claim -->): EX, G, L, RA, RB, RC, RCA, RH, RM, RN, RNA, RND, RQ, RR, RS, RSR, RT, RV. Each one was paired with one battlecatsinfo stage category by comparing enemy lists stage by stage (`family_pairing` in registry/checks/battlecatsinfo_stage_crosscheck.yml). The family code is a file-name prefix; which in-game menu a family belongs to is not stated by a counted source, so this dataset does not name the families.

Not published:
- The main chapters (files `stageNN.csv`, `stageW*`, `stageSpace*`, `stageZ*` and `stageNormal*`). BCU reads them with separate, hard-coded layouts per chapter that were not cross-checked.
- The `DM` family. battlecatsinfo does not publish it and BCU skips it, so there is no second reading.
- The game's own numeric map IDs (for example the first column of Map_option.csv). The link between a file family and that number rests on BCU's folder names, which are not in its repository, and on matching map names; it is recorded for later in docs/DECISIONS.md (D-33) and not published.

### How a stage file is read

Line 1 is the castle line, line 2 the stage line, then one spawn line per enemy. Reading stops at the first line that does not start with a digit, or that starts with `0,` (an empty spawn slot); comments after `//` are ignored. This is how BCU's Stage.java (lines 198 to 253) reads the file, and battlecatsinfo's lines agree.

Spawn line rules, each followed by both BCU and battlecatsinfo (agreement in the stage cross-check file):
1. `enemy_id` is the raw value minus 2.
2. The three times (first spawn, shortest and longest respawn) are the raw value times 2, in frames.
3. Swap rule: outside timed stages, when the base trigger (index 5) is above 100 and the magnification (index 9) is 100, the two are swapped: the magnification is the index 5 value and the trigger is 100 (BCU Stage.java line 224).
4. The magnification is 100 when the line has no index 9. The attack magnification is index 11 when it is present and not 0, otherwise the same as the hit point magnification.
5. The line whose enemy is the stage's `enemy_base_enemy_id` stands in for the enemy base; its `base_hp_trigger` is 0 and `is_enemy_base` is true.
6. In timed stages (`time_limit_min` above 0) the trigger is not swapped. BCU reads it there as damage dealt to the base, not a percent; battlecatsinfo also shows large values as hit points for some timed stages.

### Which stage features are in the tables

| Feature | In the tables? | Where, and status |
|---|---|---|
| Enemy, count, first spawn and respawn timing | yes | `stage_spawns`; cross-checked\* |
| Base hit point trigger | yes | `stage_spawns.base_hp_trigger`; cross-checked\* |
| "First spawn counts from the trigger" flag | yes | `stage_spawns.first_spawn_after_trigger`; single-source (BCU explains it, battlecatsinfo only shows the sign) |
| Cat deaths trigger | yes | `stage_spawns.cat_deaths_trigger`; cross-checked\* |
| Boss flags (boss, boss with shockwave) | yes | `stage_spawns.boss_code`; cross-checked\* |
| Magnification per spawn line (hit points and attack) | yes | `stage_spawns.magnification_hp_pct`, `magnification_atk_pct`; cross-checked\* |
| Enemy base hit points, field width, most enemies at once | yes | `stages`; cross-checked\* |
| Enemy standing in for the base | yes | `stages.enemy_base_enemy_id`, `stage_spawns.is_enemy_base`; cross-checked\* |
| Time limit | yes | `stages.time_limit_min`; single-source |
| Lane layers | yes | `stage_spawns.layer_front`, `layer_back`; single-source |
| Star or crown magnification (per map difficulty) | no | lives in MapStageData files; not read in v1 |
| Restrictions (rarity, cost, deploy limits) | no | Stage_option.csv is keyed by the game's numeric map IDs, which are not published (see above) |
| Boss guard (barrier until the bosses fall) | no | BCU only, no second source |
| Score values, enemy production interval, background | no | listed by index under `not_published` in the registry |
| Main chapter stages | no | see above |

