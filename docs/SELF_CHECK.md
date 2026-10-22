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
