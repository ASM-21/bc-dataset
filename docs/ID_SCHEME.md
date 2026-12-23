# ID scheme

The IDs and key names below are the suite contract (CLAUDE.md section 8). Other suite tools join on exactly these names. Tests enforce primary key uniqueness and foreign keys on every build (`bc-dataset validate`, gate `keys`).

Sources are cited in registry/columns.yml under each key column. "BCU" is Battle Cats Ultimate (BCU_java_util_common at 8920447e) and "nyanko" is the data crate in Battle-Cats-Complete at 9597acbc. Both were read to learn the formats; nothing was copied. Only BCU and the battlecatsinfo value check count toward `cross-checked` (decision D-29); nyanko is cited for understanding.

## Keys

| Key | Type | Rule | Status |
|---|---|---|---|
| `region` | string | `en`, `jp`, `kr` or `tw`, from the BCData folder name (for example `15.6.1en`). | single-source (BCData layout) |
| `game_version` | string | The version part of the folder name, as written, for example `15.6.1`. Compare as integer tuples. | single-source |
| `unit_id` | integer | The number in the raw file name `unitNNN.csv` minus 1. The Cat, `unit001.csv`, is `unit_id` 0. | single-source (agrees with battlecatsinfo, a consistency check, D-53): BCU reads unit folder N as unit N and file `unit` + N + 1; battlecatsinfo's id 0 is the Cat (decision D-6). The wiki's Cat Release Order ([revision 514398](https://battlecats.miraheze.org/w/index.php?title=Cat_Release_Order&oldid=514398)) uses the same numbers: Cat 0, Axe Cat 2, and all ten units in the wiki sample (OQ-6 settled) |
| `form` | integer | Row k of `unitNNN.csv` is form k: 0 normal, 1 evolved, 2 true, 3 ultra. | single-source: BCU (form i reads row i); nyanko says the same ("each row describes one form in ascending order beginning with the normal form") but does not count (D-29) |
| `enemy_id` | integer | Row k of `t_unit.csv` after its 2 header lines. | single-source: BCU skips 2 lines; nyanko `HEADER_LINES = 2` agrees but does not count (D-29). The enemy value check against battlecatsinfo (hit points equal on <!-- claim:xcheck-en-enemy_stats-hp -->788 of 788<!-- /claim --> EN enemies) uses this numbering. **Two wiki numberings:** the Enemy Release Order ([revision 514267](https://battlecats.miraheze.org/w/index.php?title=Enemy_Release_Order&oldid=514267)) lists IDs 0 and 1 as "Empty" and Doge as 2, so its number is `enemy_id` + 2, as for all ten enemies in the wiki sample (Crazed Cat is `enemy_id` 75, wiki 77). The version update pages list new enemies by `enemy_id` itself (corrected 2026-11-11: Deathshund is 744 on Version_14.7_Update, [revision 508997](https://battlecats.miraheze.org/w/index.php?title=Version_14.7_Update&oldid=508997), and 746 on the Enemy Release Order). Stage files use the same + 2 offset (rule 1 under Stages). |
| `stage_id` | string | `<family>-<map>-<stage>` from the raw file name `stage<family><map>_<stage>.csv`, with the map as 3 digits and the stage as written in the file name (2 digits, or 3 for stage numbers above 99, such as `L-000-100` for `stageL000_100.csv`), for example `RS-000-00` for `stageRS000_00.csv`. See "Stages" below. | single-source (agrees with battlecatsinfo, a consistency check, D-53): BCU splits the file name into map and stage (MapColc.java lines 1388 to 1392); battlecatsinfo's stages with the same map and stage numbers hold the same enemy lists, family by family |
| `line_index` | integer | Position of a spawn line in its stage file, from 0, in file order. | single-source (agrees with battlecatsinfo, a consistency check, D-53): BCU reads the lines in this order (and stores them reversed); battlecatsinfo lists them in file order |

Two enemies with stats and no EN name in these files (14.7.0 and 15.6.1), `enemy_id` 595 and 601, are named on the wiki (Tiger Doge, and Secret Crush Base, an enemy base). This dataset does not copy names from the wiki, so they stay without a `names` row in EN; the names were seen during the wiki sample and are recorded here only so a reader can find them.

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
| `stage_families` | region, stage_family | every family in `stages` has a row, and no other (gate) |
| `stage_maps` | region, stage_family, map_index | the family and map have rows in `stages` (gate) |
| `stage_restrictions` | region, stage_id, rule_index | region, stage_id -> stages; region, unit_group_id -> unit_groups (when not empty) |
| `unit_groups` | region, unit_group_id | |
| `unit_group_members` | region, unit_group_id, unit_id | region, unit_group_id -> unit_groups; region, unit_id -> units |
| `enemy_abilities` | region, enemy_id, ability | region, enemy_id -> enemies |

`names` leaves the keys of the other entity types empty: enemy names have no `unit_id`, `form` or `stage_id`; unit names have no `enemy_id` or `stage_id`; stage names have only `stage_id`.

## Which forms are listed (`units.form_count`)

Most raw unit files hold 3 rows whether or not the unit has a true form (Stage 1, OQ-5). Publishing every row would show forms that do not exist. BCU counts the unit's animation folders (Unit.java lines 127 to 132), which BCData does not include, and nyanko takes every row. So this dataset lists forms by a derived rule (D-60, 2026-11-11):

1. The count is cell 2 of the unit's row in `DataLocal/nyankoPictureBookData.csv` (row k is `unit_id` k). BCSFE-Python, fieryhenry's save editor, reads that cell as the unit's `total_forms` (cat.py lines 299, 324 and 334 at 85fb94cb; read only, GPL-3.0). Forms 0 to count - 1 are listed, but never more forms than the stat file has rows: in en, kr and tw 15.1.0 to 15.3.0 some picture book rows count a form whose stats are not in the files yet, and such units are listed in the state summary as `forms_beyond_stat_file` (D-66). A count below 1 or above 4 stops the build.
2. A unit with no row in that file (the file can be shorter than the unit list, as it is in en, kr and tw 14.7.x, 15.0.x and 15.6.x, where the last few unit files have no row; D-63) falls back to unitbuy.csv: form 2 when index 23 is not 0 or index 25 or 20 is not -1, form 3 when also index 24 is not 0 or index 26 is not -1 (BCU and nyanko read these as true and ultra form fields), and only as far as the file has rows.

Names are no longer evidence for a form. The earlier rule (D-18) also counted a real-looking third or fourth name, and that over-counted: the wiki says Coastal Explorer Kanna (en `unit_id` 714) and Baozi Cat (jp 202) have 2 forms, the files only hold an unused name and description for a third (registry/checks/wiki_form_counts.csv). The picture book count gives 2 for both, and agrees with the earlier rule everywhere else except units that only the names supported (kr 635 and 648, tw 77 and 622) and a few unnamed units outside the Cat Guide.

The rule agrees with battlecatsinfo's form counts on <!-- claim:xcheck-en-units-form_count -->867 of 874<!-- /claim --> EN <!-- claim:xcheck-version-en -->15.6.1<!-- /claim --> units (registry/checks/battlecatsinfo_crosscheck.yml lists the rest). battlecatsinfo counts from JP 15.7.1, and every listed unit is a regional or version difference (D-67): Voli (401) has 3 forms in 15.6.1 and 4 in JP 15.7.2, as the wiki dates its Ultra Form to 15.7; units 472, 479, 567, 746 and 754 have a third form in battlecatsinfo's JP-based count but not in the EN picture book file. Heracrist (471): the wiki dates its True Form to version 13.6, and the JP files gain it then (picture book count 2 at JP 13.5.0, 3 at 13.6.0), but the en, kr and tw files show no third form, in 14.7.0 or in 15.6.1, so it has 2 there and 3 in JP 15.7.2. The wiki page ([revision 518586](https://battlecats.miraheze.org/w/index.php?title=Heracrist_(Uber_Rare_Cat)&oldid=518586)) agrees in its description tabs: EN, TW and KR show two forms, and only JP shows the third, Dark Heracrist. That is a template, not a statement in words, so the sheet records it as a `template match` (registry/checks/wiki_form_counts.csv, OQ-5, D-76). Because the count is read per region, one unit can list a different number of forms in different regions; those cases are in registry/regional_differences.yml.

<!-- caveat:form-count-rule -->`form_count` is read from the picture book file, which a save editor reads as the number of forms; the meaning rests on that one reading and on the wiki cases in registry/checks/wiki_form_counts.csv, so it is single-source. It is per region and per game version: a form the game added later, or that a region gets later, is missing until the files have it.

## Placeholder units (D-61)

Some unit files only repeat the Cat's values. The wiki's Stealth Cat (`unit_id` 788, [revision 505198](https://battlecats.miraheze.org/w/index.php?title=Stealth_Cat_(Special_Cat)&oldid=505198)) is exclusive to the Korean version and has the stats kr holds, while en, tw and jp hold the Cat's values under that ID. Rule: a unit is a placeholder in a region, and has no row in any unit table there, when each of its listed forms gives the same published values (stat columns and abilities) as unit 0's form in the same position, and the region's name file gives it no name (D-61, refined in D-66 to compare listed forms, which also catches jp 15.7.2 unit 740). Its `unit_id` stays reserved; nothing is renumbered. On the 14.7.0 and 15.0.0 data this left out unit_id 155 in every region, 788 in en, tw and jp, and 497 to 500 and 741 to 745 in jp; the wiki agrees that none of them is a playable unit there (D-61). On the live data (EN, KR and TW <!-- claim:version-en -->16.0.0<!-- /claim -->, JP <!-- claim:version-jp -->16.1.0<!-- /claim -->) the same IDs are left out, plus 740 in jp (D-66). Andrew kept this rule on 2026-11-19 (D-71): placeholder units stay out, and their IDs stay reserved.

## Names

A unit form's name is the first field of its row in `Unit_Explanation<N>_<lang>.csv`. It is left out (no `names` row) when it is empty, digit-only or a placeholder, when it is the same as the previous form's name, or when it equals the previous row's first description field. The repeated-name rule is stricter than nyanko's: nyanko drops a repeated name only when the descriptions also match. Andrew kept the stricter rule on 2026-10-23 (decision D-31).

## Form labels

`unit_forms.form_label` is `normal`, `evolved`, `true` or `ultra` for forms 0 to 3. Source: nyanko's note "indexed by form (0 = Normal, 1 = Evolved, 2 = True, 3 = Ultra)"; BCU uses the folder suffixes f, c, s, u in the same order. These are plain labels, not in-game text.

## Rarity codes

`units.rarity_code` is the raw code from unitbuy.csv index 13 (BCU and nyanko agree on the index). No source in reach gives English names for the codes. battlecatsinfo's `data/units_scheme.json` (MIT, commit 4baf8c1b, line 2) lists six labels in code order, in Traditional Chinese: 基本, EX, 稀有, 激稀有, 超激稀有, 傳説稀有 (codes 0 to 5). That mapping is single-source and is not used in any table.

`units.rarity_label` gives one English label per code, the same in every region (D-81):

| Code | `rarity_label` | Key in 14.7.0en resLocal/localizable.tsv |
|---|---|---|
| 0 | Normal | `rarity_name_1`, `picBook_Rarity0` |
| 1 | Special | `rarity_name_2`, `picBook_Rarity1` |
| 2 | Rare | `rarity_name_3`, `picBook_Rarity2` |
| 3 | Super Rare | `rarity_name_4`, `picBook_Rarity3` |
| 4 | Uber Super Rare | `picBook_Rarity4` (`rarity_name_5` says "Uber Rare") |
| 5 | Legend Rare | `rarity_name_6` (`picBook_Rarity5` says "Legendary") |

Any other code gives an empty label. Which of the two sets the game shows on which screen is still open (OQ-16).

## Star codes (`enemies.star_code`)

| Code | Meaning | Sources |
|---|---|---|
| 0 | none of the treasure-based multipliers below | BCU (DataEnemy.java lines 245 and 246) |
| 1 | Starred Aliens: the Anti-Starred Alien treasures set the multiplier | BCU uses its starred-enemy treasure for code 1 (Treasure.java line 459 at 8920447e); the wiki shows a starred alien's stats "with 1,500% Anti-Starred Alien Treasures" ([General GreGory, revision 514314](https://battlecats.miraheze.org/w/index.php?title=General_GreGory&oldid=514314)) |
| 2, 3, 4 | The Cat God, Cat God and Final Boss Giga-God: the Cats of the Cosmos chapter 1, 2 and 3 Mystery Mask treasures | BCU uses one treasure each, gods[0] to gods[2] (Treasure.java line 461); the wiki names the bosses and the treasures ([The Cat God, 515148](https://battlecats.miraheze.org/w/index.php?title=The_Cat_God&oldid=515148), [Cat God, 515162](https://battlecats.miraheze.org/w/index.php?title=Cat_God&oldid=515162), [Final Boss Giga-God, 507459](https://battlecats.miraheze.org/w/index.php?title=Final_Boss_Giga-God&oldid=507459)) |

The column holds the code only; the names above are the wiki's (D-65, OQ-30).

## Ability keys

`unit_form_abilities.ability` takes one of the <!-- claim:ability-count -->47<!-- /claim --> keys in the `abilities` list of registry/columns.yml. Each key is a label chosen for this dataset, with the raw index, presence rule and sources next to it. Keys are stable: a key is never reused for a different meaning.

`enemy_abilities.ability` takes one of the <!-- claim:enemy-ability-count -->35<!-- /claim --> keys in the `enemy_abilities` list (raw indices into t_unit.csv). Where BCU applies the same effect to cats and enemies, the key is the same as in `unit_form_abilities` (for example `freeze`, `wave`, `surge_immune`). Keys only enemies have: burrow, revive, kamikaze, barrier, warp, aku_shield and death_surge. Primary key: (`region`, `enemy_id`, `ability`).

## Stages

`stage_id` is built from the raw stage file name and nothing else, so it needs no numbering table and does not change between versions or regions. Example: `stageRS000_00.csv` is `RS-000-00`, `stageEX012_03.csv` is `EX-012-03`. The family code is kept as written (`RS`, `RNA`, `EX`, `G` and so on). Do not join it with another tool's numeric stage IDs: battlecatsinfo, for example, numbers its categories differently, so the same number means a different stage there.

Published families (<!-- claim:stagecheck-family-count -->18<!-- /claim -->): EX, G, L, RA, RB, RC, RCA, RH, RM, RN, RNA, RND, RQ, RR, RS, RSR, RT, RV. Each one was paired with one battlecatsinfo stage category by comparing enemy lists stage by stage (`family_pairing` in registry/checks/battlecatsinfo_stage_crosscheck.yml). The family code is a file-name prefix. `stage_families` gives battlecatsinfo's English and Japanese name for the paired category (for example RS is battlecatsinfo's "Special Stages"); these are battlecatsinfo's community labels, single-source (D-49), not text from the game files. Primary key: (`region`, `stage_family`).

The L family includes `L-000-100` to `L-000-112`: the wiki's Underground Labyrinth page ([revision 510178](https://battlecats.miraheze.org/w/index.php?title=Underground_Labyrinth&oldid=510178)) lists 113 possible stages, of which each event uses 100, so these 13 are real alternates in the pool and stay in `stages` (audit 2, item 1, D-65).

Not published:
- The main chapters (files `stageNN.csv`, `stageW*`, `stageSpace*`, `stageZ*` and `stageNormal*`). BCU reads them with separate, hard-coded layouts per chapter that were not cross-checked.
- The `DM` family. battlecatsinfo does not publish it and BCU skips it, so there is no second reading.
- The game's own numeric map numbers (the first column of Map_option.csv and Stage_option.csv). They are read to attach restrictions and star levels to stages (below), but not published (D-33): the link rests on one counted source.

### The game's map numbers (D-44)

Stage_option.csv and Map_option.csv name a map by a number: collection times 1,000 plus the map number inside the family (BCU MapColc.java lines 39 and 42). Which collection number belongs to which file family is recorded in registry/stage_families.yml (`map_option_collection`), from this rule, applied by `bc-dataset crosscheck --input` (`map_links` in the stage check file):
1. Candidates are the collection numbers with exactly as many Map_option.csv lines as the family has maps.
2. For each candidate, count the family's maps whose Stage_option.csv rules and star list equal battlecatsinfo's map row for the paired category, and how many of those carry information (a rule, or a star list other than one level at 100%).
3. The link holds when one candidate is best alone, has at least one informative agreeing map, and agrees on at least 90% of the family's maps.

Links that hold (family and collection number, the same in all four regions): <!-- claim:links-jp -->EX 4, RA 24, RB 14, RC 2, RN 0, RNA 13, RND 34, RR 11, RS 1, RSR 36<!-- /claim -->. The other families' links are UNKNOWN (OQ-27); none of them has a Stage_option.csv rule, so only their star levels are missing. The link is single-source: BCU's own collection table uses its asset folder codes, which it does not tie to the file families in its code.

### Stage restrictions (D-46)

`stage_restrictions` has one row per Stage_option.csv rule and stage it applies to. Primary key: (`region`, `stage_id`, `rule_index`), where `rule_index` is the rule's position, from 0, among the file's lines for the same map number. A rule for the whole map (raw stage -1, `applies_to_whole_map` true) is listed for every stage file of the map; a rule for one stage only for that stage. `star_level` is empty when the rule applies at every star level.

How rules combine (BCU Stage.getLim lines 310 to 318 and Limit.combine lines 100 to 129; battlecatsinfo template/js/stage.js lines 654 to 669 and 1240 to 1247, which follow BCU's logic line by line, so independence is unproven): for a stage at star level s, take every rule whose `star_level` is empty or s; then rarity masks are intersected (an empty mask sets no limit), the smallest deploy limit wins, `first_row_only` is true if any rule says so, the highest `cost_min` and the lowest `cost_max` win (empty means no bound), and unit groups are merged. No combined view is published.

`unit_group_id` points to `unit_groups` (primary key `region`, `unit_group_id`): `list_type` allow means only the units in `unit_group_members` may be deployed, deny means they may not. `unit_group_members` has primary key (`region`, `unit_group_id`, `unit_id`); `unit_id` is the dataset's unit_id (both sources read the cells on the same 0-based scheme).

### Star levels (D-45, D-50)

`stage_maps` has one row per map of a linked family. Primary key: (`region`, `stage_family`, `map_index`), the same family and map numbers as in `stages`. `star_count` is how many star levels the map has (the request that started this table calls them crowns), and `star_k_magnification_pct` is the percent that multiplies each spawned enemy's hit point and attack magnification at star level k (empty above `star_count`). Whether it also applies to the enemy-base line and the castle is disputed between the sources (OQ-28) and not described.

### How a stage file is read

Line 1 is the castle line, line 2 the stage line, then one spawn line per enemy. Reading stops at the first line that does not start with a digit, or that starts with `0,` (an empty spawn slot); comments after `//` are ignored. This is how BCU's Stage.java (lines 198 to 253) reads the file, and battlecatsinfo's lines agree.

Spawn line rules, each followed by both BCU and battlecatsinfo (agreement in the stage cross-check file):
1. `enemy_id` is the raw value minus 2.
2. The three times (first spawn, shortest and longest respawn) are the raw value times 2, in frames.
3. Swap rule: outside timed stages, when the base trigger (index 5) is above 100 and the magnification (index 9) is 100, the two are swapped: the magnification is the index 5 value and the trigger is 100 (BCU Stage.java line 224).
4. The magnification is 100 when the line has no index 9. The attack magnification is index 11 when it is present and not 0, otherwise the same as the hit point magnification.
5. The line whose enemy is the stage's `enemy_base_enemy_id` stands in for the enemy base; its `base_hp_trigger` is 0 and `is_enemy_base` is true.
6. In timed stages (`time_limit_min` above 0) the trigger is not swapped. BCU reads it there as damage dealt to the base, not a percent; battlecatsinfo also shows large values as hit points for some timed stages. Where the enemy base is a dummy with unlimited hit points, the wiki reads the trigger the same way, "when the base takes N damage" ([Crimson Trial, RR-000-00, revision 271565](https://battlecats.miraheze.org/w/index.php?title=Arena_of_Honor/Crimson_Trial&oldid=271565)); values there run into the millions.
7. Many stage files end with a Ms. Sign line whose first spawn is at 27,000 frames (15 minutes). The wiki leaves such lines out unless they spawn as a boss; the tables keep them, as the files have them.

### Which stage features are in the tables

| Feature | In the tables? | Where, and status |
|---|---|---|
| Enemy, count, first spawn and respawn timing | yes | `stage_spawns`; single-source, agrees with battlecatsinfo |
| Base hit point trigger | yes | `stage_spawns.base_hp_trigger`; single-source, agrees with battlecatsinfo |
| "First spawn counts from the trigger" flag | yes | `stage_spawns.first_spawn_after_trigger`; single-source (BCU explains it, battlecatsinfo only shows the sign) |
| Cat deaths trigger | yes | `stage_spawns.cat_deaths_trigger`; single-source, agrees with battlecatsinfo |
| Boss flags (boss, boss with shockwave) | yes | `stage_spawns.boss_code`; single-source, agrees with battlecatsinfo |
| Magnification per spawn line (hit points and attack) | yes | `stage_spawns.magnification_hp_pct`, `magnification_atk_pct`; single-source, agrees with battlecatsinfo |
| Enemy base hit points, field width, most enemies at once | yes | `stages`; single-source, agrees with battlecatsinfo |
| Enemy standing in for the base | yes | `stages.enemy_base_enemy_id`, `stage_spawns.is_enemy_base`; single-source, agrees with battlecatsinfo |
| Time limit | yes | `stages.time_limit_min`; single-source |
| Lane layers | yes | `stage_spawns.layer_front`, `layer_back`; single-source |
| Star (crown) magnification per map | yes, the linked families (RND added on the live data, D-67) | `stage_maps`; single-source (value and map link) |
| Restrictions (star level, rarity, deploy limit, first lineup row, cost range, unit groups) | yes, the linked families | `stage_restrictions`, `unit_groups`, `unit_group_members`; single-source (values and stage link) |
| Family labels | yes | `stage_families`; single-source (battlecatsinfo) |
| Boss guard (barrier until the bosses fall) | no | BCU only, no second source |
| Score values, enemy production interval, background | no | listed by index under `not_published` in the registry |
| Main chapter stages | no | see above |

