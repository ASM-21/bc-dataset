# Stage 2 self-check (5 records)

This is the 5-record self-check that CLAUDE.md A12 asks of Stage 2. **It is not the audit.** The Stage 3 audit, by a fresh session, re-derives at least 20 records and tries to break each headline claim.

Method, 2026-10-22: five output rows were drawn at random (Python `random.Random(5)`, one per table and region listed below) from the local build of the BCData GitHub copy at ce139aac. Each value was then read from the raw file with `sed` and `awk`, without the builder's code, and compared by hand. Raw indices are 0-based; awk fields are 1-based.

| # | Record | Raw source read | Result |
|---|---|---|---|
| 1 | en `unit_form_stats`, unit_id 387, form 1 | `14.7.0en/DataLocal/unit388.csv`, line 2 | match: hp, knockbacks, speed, attack 1, range, cost (indices 0 to 6), recharge (index 7 raw value doubled), area flag (12 = 0), foreswing (13), long distance (44, 45 = 0), hits 2 and 3 (59 to 62 = 0), time between attacks (index 4 = 0, so 0 frames), `targets_alien` true from index 21 = 1; indices 78 and 96 are past the end of the row, so read as 0 (false) |
| 2 | jp `enemy_stats`, enemy_id 759 | `15.0.0jp/DataLocal/t_unit.csv`, line 762 (759 + 2 header lines + 1) | match: hp, knockbacks, speed, attack 1, range, money (indices 0 to 6), area flag (11 = 1), foreswing (12), long distance (35, 36), hits 2 and 3 (55 to 58) |
| 3 | kr `unit_form_abilities`, unit_id 415, form 1, knockback | `14.7.0kr/DataLocal/unit416.csv`, line 2 | match: index 24 = 30, so knockback with chance 30. The same row has index 35 = 100 and 36 = 2 with index 94 not 1, and the output also has a `wave` row with chance 100 and level 2. No other ability index in the registry is non-zero |
| 4 | tw `names`, unit_id 681, form 0 | `14.7.0tw/resLocal/Unit_Explanation682_tw.csv`, line 1, first `|` field | match |
| 5 | en `units`, unit_id 29 | `14.7.0en/DataLocal/unitbuy.csv` line 30, `unitlevel.csv` line 30, `unit030.csv`, `Unit_Explanation30_en.csv` | match: rarity (13), max level (50), max plus level (51), the 20 growth values. form_count 2: the stat file has 3 rows, unitbuy indices 20, 25, 26 are -1 and 23, 24 are 0, and the third name equals the second, so the rule lists 2 forms |

All five records match. Nothing was changed as a result.

What this does not cover: the meaning of each column (that rests on the cited sources and the human checks), the other three regions for each table, abilities with distances or variants, and every gate. Those are for the audit.

## Increment self-check (5 records of the new tables)

**This is not the audit.** The audit of this increment has not been run.

Method, 2026-10-29: five rows were drawn with Python `random.Random(20261029).sample(pool, 5)`, where the pool is every row of `stages`, `stage_spawns` and the stage rows of `names`, in all four regions, from a local build of the BCData GitHub copy at ce139aac. Each value was then read from the raw file with `sed`, without the builder's code, and compared by hand with the rules in docs/ID_SCHEME.md ("Stages").

| # | Record | Raw source read | Result |
|---|---|---|---|
| 1 | kr `stage_spawns`, RC-149-00, line_index 1 | `14.7.0kr/DataLocal/stageRC149_00.csv`, line 4 (the second spawn line) | match: raw enemy 48 minus 2 = 46, count 3, first spawn 500 x2 = 1000, respawn 120 and 180 x2 = 240 and 360, trigger 100, layers 0 and 9, boss 0, magnification 400 (no index 11, so attack 400); stage line index 6 is 0, so no enemy-base line |
| 2 | jp `names`, stage RN-015-01 | `15.0.0jp/resLocal/StageName_RN_ja.csv`, line 16 (map 15), second `,` field | match |
| 3 | jp `stages`, RA-018-04 | `15.0.0jp/DataLocal/stageRA018_04.csv`, line 2 | match: width 4500, enemy base hp 375000, most enemies 12, index 6 is 0 so no base enemy, index 7 is 0 so no time limit |
| 4 | kr `stage_spawns`, RS-343-03, line_index 0 | `14.7.0kr/DataLocal/stageRS343_03.csv`, line 3 | match: enemy 38 minus 2 = 36, count 0 (no limit), first spawn 0, respawn 400 and 500 x2 = 800 and 1000, layers 4 and 9, magnification 100; the stage's base enemy is 650 minus 2 = 648, not 36, so `is_enemy_base` is false |
| 5 | jp `stage_spawns`, RNA-006-00, line_index 2 | `15.0.0jp/DataLocal/stageRNA006_00.csv`, line 5 | match: enemy 4 minus 2 = 2, count 0, first spawn 0, respawn 90 and 300 x2 = 180 and 600, layers 0 and 8, magnification 4000 |

All five records match. Nothing was changed as a result. Not covered: the swap rule, the enemy-base line, timed stages and the cat-deaths trigger on real rows (the stage cross-check and tests/test_stages.py cover them), and whether the field meanings are right in the game (HUMAN_VERIFICATION step 4).

## Increment 2 self-check (5 records of the new fields)

**This is not the audit.** The audit of this increment has not been run.

Method, 2026-11-02: one row each was drawn from `stage_restrictions`, `stage_maps`, `enemy_abilities`, `unit_group_members` and `enemies` (for `star_code`), in that order, with Python `random.Random(20261102)`: for each draw, `rng.choice` over the region codes, then `rng.choice` over that region's CSV rows, from a local build of the BCData GitHub copy at ce139aac. Each value was then read from the raw file with `grep`, `sed` and `awk`, without the builder's code, and compared by hand with the rules in docs/ID_SCHEME.md.

| # | Record | Raw source read | Result |
|---|---|---|---|
| 1 | en `stage_restrictions`, RN-041-00, rule_index 0 | `14.7.0en/DataLocal/Stage_option.csv` line 86, `41,3,-1,6,0,0,0,0,0,` (the only line for map number 41; RN is collection 0, so map 41) | match: star 3 so `star_level` 4, stage -1 so `applies_to_whole_map` (the map has 6 stage files, each gets the rule), rarity mask 6, deploy limit, row, costs and group 0 so empty or false |
| 2 | jp `stage_maps`, RC map 42 | `15.0.0jp/DataLocal/Map_option.csv` line 511, `2042,3,100,200,300,300,...` (RC is collection 2) | match: 3 star levels at 100, 200 and 300; the fourth cell (300) is beyond the count, so `star_4_magnification_pct` is empty |
| 3 | tw `enemy_abilities`, enemy 170, slow | `14.7.0tw/DataLocal/t_unit.csv` line 173 (170 + 2 header lines + 1) | match: index 23 = 20 (chance), index 24 = 60 (frames) |
| 4 | jp `unit_group_members`, group 7, unit 678 | `15.0.0jp/DataLocal/Charagroup.csv` line 8, `7,stage_restriction_charagroup_7,0,677,678,679` | match: type 0 so `unit_groups.list_type` allow; members 677, 678 and 679 |
| 5 | tw `enemies`, enemy 197, `star_code` | `14.7.0tw/DataLocal/t_unit.csv` line 200, index 69 | match: 0 |

All five records match. Nothing was changed as a result. Not covered: whether the map-number link of each family is right in the game (it rests on battlecatsinfo, D-44), parameters of the rarer enemy abilities (the battlecatsinfo comparison covers every enemy), and every gate.
