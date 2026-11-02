# Human verification

Checks only a person can do, ordered by impact (CLAUDE.md A8). The build environment could not reach the Battle Cats Wiki on Miraheze and cannot play the game, so none of these has been done yet. Each step is sized so that a player who has never seen this repo can finish one item in under five minutes. Steps 1, 2 and 4 are what turn registry statuses from `single-source` into `confirmed`.

Never send anything from your account: no transfer codes, no confirmation codes, no save files.

## How to record a result

- **Wiki checks (steps 1, 2 and 4):** fill in the empty columns of the check sheet named in the step, in `registry/checks/`. Use a wiki link to a fixed page revision: on the wiki page, open "View history", click the newest date, and copy that URL (it contains `oldid=`). Put `match`, `differs` or `not shown` in `result`. Open a pull request, or attach the edited file to an issue.
- **In-game checks:** write one golden case per value in `tests/golden/`, in the format of `schemas/golden_case.schema.json`, for example `tests/golden/en-unit_form_stats-0-0-hp.yml`:

  ```yaml
  schema_version: "1.0.0"
  observed_by: your-github-name
  observed_on: "2026-11-01"
  kind: in-game
  evidence: "issue #12, screenshot of the Cat Guide page"
  region: en
  game_version: "15.6.0"
  table: unit_form_stats
  key: {unit_id: 0, form: 0}
  column: hp
  expected: 100
  ```

  Every golden case records the game version and region it was seen in. The harness (`make test` against the samples, `bc-dataset golden --out <build>` against a full build) compares a case only with tables of the same region and the same game version, and reports any other case as waiting.

  <!-- caveat:golden-old-data -->The tables are older than the game players have today: the build uses the BCData GitHub copy (EN, KR and TW <!-- claim:version-en -->14.7.0<!-- /claim -->, JP <!-- claim:version-jp -->15.0.0<!-- /claim -->), and the live upstream stays off until Andrew decides (D-2). So an in-game check recorded today, on a newer version, waits: it is kept in tests/golden/ and compared only once tables of that version exist. Wiki checks that cite a page revision for the version the tables hold (steps 1, 2 and 4) can be compared now.
- When the 10-unit and 10-enemy samples for a column all match, a maintainer changes that column's `status` to `confirmed` in registry/columns.yml and runs `make registry-schemas dictionary`.

## Steps

By impact, steps 15 to 18 (added in the second increment, for bc-counters) come right after step 4; they are numbered at the end so that earlier references keep their numbers.

1. **Unit stats against the wiki (10 units, 2 forms each).** Open `registry/checks/wiki_sample_units.csv`. For one `unit_id` at a time: search the wiki for the `en_name`, open its page, find the stats for that form, and copy each value shown into `wiki_value`, with the level the page shows in `wiki_level_shown`. The dataset holds level 1 values with no treasure, so if the page only shows another level, record it anyway and say which level. Frames: the dataset counts frames at 30 per second (BCU uses 30); if the page shows seconds, record the seconds. One unit is one item.
2. **Enemy stats against the wiki (10 enemies).** Same as step 1 with `registry/checks/wiki_sample_enemies.csv`. The dataset holds values at 100% magnification. Record the magnification the page uses in `wiki_magnification_shown`.
3. **Form counts.** `registry/checks/battlecatsinfo_crosscheck.yml`, under `results` for region `en`, `units`, `form_count`, lists units where this dataset and battlecatsinfo disagree on how many forms a unit has. For each listed unit, open its wiki page and note how many forms it had in version 14.7 of the English game (the page history or the "true form added" note). Record it as a comment in an issue titled "Form count check". This tests the rule in docs/ID_SCHEME.md (OQ-5).
4. **Stage spawns against the wiki (5 stages).** Open `registry/checks/wiki_sample_stages.csv`. For one stage at a time: search the wiki for the `stage_en_name`, open its page and find the enemy list. For each line, copy what the page shows for the enemy's count, magnification, first appearance time, base hit point trigger and boss mark into `wiki_value`. The dataset counts time in frames (30 per second); if the page shows seconds, record seconds. Put `match`, `differs` or `not shown` in `result`. One stage is one item. This tests the stage rules in docs/ID_SCHEME.md (OQ-8).
5. **Unit numbering.** Open the wiki's Cat Dictionary or unit list. Note the number shown for the Cat and for Axe Cat. This dataset has the Cat as `unit_id` 0 and Axe Cat as 2. Record whether the wiki numbers from 0 or 1 in an issue (OQ-6). This does not change the IDs; it tells the README what to say.
6. **Displayed cost.** In the game, open the lineup cost for the Cat, Tank Cat and Axe Cat while on the first chapter of Empire of Cats, and again on a later chapter. Compare with `cost_eoc1_raw` in samples/en/unit_form_stats.csv. Record each as a golden case with `column: cost_eoc1_raw` only if the first-chapter value matches; otherwise open an issue with both numbers (OQ-3).
7. **One ability per type.** `registry/checks/ability_examples.csv` lists one unit form for each ability. For one row: open that unit in the game's Cat Guide (or its wiki page), check that the ability is listed, and copy the shown chance, duration or level into `game_shows`. Set `result`. One row is one item.
8. **Target traits.** For Axe Cat (`unit_id` 2, form 0), the dataset says `targets_red` is true and the other `targets_*` columns are false, and lists `strong_against`; check on the wiki which traits Axe Cat targets. Do the same for one unit with each `targets_*` column true (pick from a full build). This tests OQ-19.
9. **unit_id 788 in EN.** Check whether a unit whose raw file is unit789.csv exists in the English game and what its stats are on the wiki. In en and tw this dataset shows the Cat's values for it; in kr it shows different values (OQ-18).
10. **Regional differences.** Pick one entry from `registry/regional_differences.yml` (for example a `max_plus_level` difference between en and tw) and check the plus-level cap in each region on the wiki or in game (OQ-17).
11. **Forgejo access (Andrew).** The robots.txt half is done: it was fetched from GitHub Actions on 2026-10-22 and is Forgejo's default file (docs/RECON.md section 3b). It disallows the web paths for raw files, archives, release downloads and the API, but not git's clone and fetch paths. What remains is to ask fieryhenry how bc-dataset may fetch BCData (git clone, releases, or not at all). Andrew has put this on hold; the live fetch stays off until he decides (OQ-1, OQ-2, D-2).
12. **Rarity names shown in game.** The EN game files hold two English label sets that differ for codes 4 and 5 (docs/ID_SCHEME.md, "Rarity codes"). In the EN game, pick one unit with `rarity_code` 4 and one with `rarity_code` 5 (from `units` in a full build, with their names from `names`), open each one's Cat Guide page and write down the rarity word the game shows. Do the same in a JP, KR or TW game if you have one, since their two sets differ for code 0. Record it in an issue with a screenshot (OQ-16).
13. **Cat Guide membership.** In the EN game's Cat Guide, check whether units 29, 45 and 54 appear (in the raw file `nyankoPictureBookData.csv` their first field is 0, while most units have 1). Record in an issue what you see; this decides whether `in_cat_guide` can be published (OQ-23).
14. **Fandom staleness.** Open one Fandom unit page revision and check whether it says it is up to date only until version 13.6 (OQ-14).
15. **A stage with a restriction (bc-counters).** In a full build, pick one stage from `stage_restrictions` with `deploy_limit` set (for example from an RN map) and one with `unit_group_id` set. In the game (or on the stage's wiki page, with its revision URL), open the stage and note the restriction text shown before battle: rarity, the most units allowed, lineup row, cost range and which units are allowed or barred. Compare with the rows (`star_level` empty means every star level). Record `match` or the difference in an issue titled "Stage restriction check", with a screenshot. This tests the map-number link (D-44) and OQ-31.
16. **Star levels of one map.** Pick one map from `stage_maps` with `star_count` 4 (for example an RN map). On the wiki page of one of its stages, note the magnification shown for each star (crown) level, and whether the enemy base or castle hit points change with the level. Record it in an issue. This tests the star columns and settles OQ-28.
17. **One enemy ability per type.** For 5 enemies from `enemy_abilities` with different abilities (for example `warp`, `burrow`, `aku_shield`, `surge`, `curse`), open each enemy's wiki page and compare the chance, duration, level, distance or hit points shown. The dataset holds values at 100% magnification; distances are in range units. Record each as a golden case or in an issue.
18. **Star codes.** For the enemies with `star_code` 2, 3 and 4 (from `enemies` in a full build), open their wiki pages and note what the page says about treasures or special multipliers. Record it in an issue (OQ-30).
