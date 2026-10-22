# Human verification

Checks only a person can do, ordered by impact (CLAUDE.md A8). The build environment could not reach the Battle Cats Wiki on Miraheze and cannot play the game, so none of these has been done yet. Each step is sized so that a player who has never seen this repo can finish one item in under five minutes. Steps 1 to 3 are what turn registry statuses from `single-source` into `confirmed`.

Never send anything from your account: no transfer codes, no confirmation codes, no save files.

## How to record a result

- **Wiki checks (steps 1 to 3):** fill in the empty columns of the check sheet named in the step, in `registry/checks/`. Use a wiki link to a fixed page revision: on the wiki page, open "View history", click the newest date, and copy that URL (it contains `oldid=`). Put `match`, `differs` or `not shown` in `result`. Open a pull request, or attach the edited file to an issue.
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

  A case is compared with the dataset only when `game_version` matches a build; otherwise it is kept for later.
- When the 10-unit and 10-enemy samples for a column all match, a maintainer changes that column's `status` to `confirmed` in registry/columns.yml and runs `make registry-schemas dictionary`.

## Steps

1. **Unit stats against the wiki (10 units, 2 forms each).** Open `registry/checks/wiki_sample_units.csv`. For one `unit_id` at a time: search the wiki for the `en_name`, open its page, find the stats for that form, and copy each value shown into `wiki_value`, with the level the page shows in `wiki_level_shown`. The dataset holds level 1 values with no treasure, so if the page only shows another level, record it anyway and say which level. Frames: the dataset counts frames at 30 per second (BCU and nyanko both use 30); if the page shows seconds, record the seconds. One unit is one item.
2. **Enemy stats against the wiki (10 enemies).** Same as step 1 with `registry/checks/wiki_sample_enemies.csv`. The dataset holds values at 100% magnification. Record the magnification the page uses in `wiki_magnification_shown`.
3. **Form counts.** `registry/checks/battlecatsinfo_crosscheck.yml`, under `results` for region `en`, `units`, `form_count`, lists units where this dataset and battlecatsinfo disagree on how many forms a unit has. For each listed unit, open its wiki page and note how many forms it had in version 14.7 of the English game (the page history or the "true form added" note). Record it as a comment in an issue titled "Form count check". This tests the rule in docs/ID_SCHEME.md (OQ-5).
4. **Unit numbering.** Open the wiki's Cat Dictionary or unit list. Note the number shown for the Cat and for Axe Cat. This dataset has the Cat as `unit_id` 0 and Axe Cat as 2. Record whether the wiki numbers from 0 or 1 in an issue (OQ-6). This does not change the IDs; it tells the README what to say.
5. **Displayed cost.** In the game, open the lineup cost for the Cat, Tank Cat and Axe Cat while on the first chapter of Empire of Cats, and again on a later chapter. Compare with `cost_eoc1_raw` in samples/en/unit_form_stats.csv. Record each as a golden case with `column: cost_eoc1_raw` only if the first-chapter value matches; otherwise open an issue with both numbers (OQ-3).
6. **One ability per type.** `registry/checks/ability_examples.csv` lists one unit form for each ability. For one row: open that unit in the game's Cat Guide (or its wiki page), check that the ability is listed, and copy the shown chance, duration or level into `game_shows`. Set `result`. One row is one item.
7. **Target traits.** For Axe Cat (`unit_id` 2, form 0), the dataset says `targets_red` is true and the other `targets_*` columns are false, and lists `strong_against`; check on the wiki which traits Axe Cat targets. Do the same for one unit with each `targets_*` column true (pick from a full build). This tests OQ-19.
8. **unit_id 788 in EN.** Check whether a unit whose raw file is unit789.csv exists in the English game and what its stats are on the wiki. In en and tw this dataset shows the Cat's values for it; in kr it shows different values (OQ-18).
9. **Regional differences.** Pick one entry from `registry/regional_differences.yml` (for example a `max_plus_level` difference between en and tw) and check the plus-level cap in each region on the wiki or in game (OQ-17).
10. **Forgejo access (Andrew).** Read https://git.battlecatsmodding.org/robots.txt in a browser and copy its text into docs/RECON.md. Ask fieryhenry how bc-dataset may fetch BCData (git clone, releases, or not at all) (OQ-1, OQ-2, D-2).
11. **English rarity names.** On the wiki, find the rarity names in the order of `rarity_code` 0 to 5 (docs/ID_SCHEME.md lists battlecatsinfo's Chinese labels in code order). Record them in an issue with a revision link (OQ-16).
12. **Fandom staleness.** Open one Fandom unit page revision and check whether it says it is up to date only until version 13.6 (OQ-14).
