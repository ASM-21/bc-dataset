# Audit 3: increment 2

Audit dates: 2026-11-02 to 2026-11-03, with one pause for a usage limit. Run by a fresh session that did not build this repo or its increments. Audited: the whole repo at `eb96afa`, with weight on the post-audit relabel `96f3120..04eb5bc` (D-41: `independence_unproven` per column, shown as `cross-checked*`) and the second Stage 2 increment `04eb5bc..eb96afa` (`stage_restrictions`, `stage_maps`, `stage_families`, `unit_groups`, `unit_group_members`, `enemy_abilities`, `enemies.star_code`; table schema 1.3.0). Every "done", "verified", "accurate" and "passes" claim was treated as unverified. docs/DECISIONS.md, docs/PROGRESS.md and the earlier audits were read only after the checks in sections A3-1 to A3-5 were done.

## Summary

**Verdict: ship after the listed fixes.** All four fixes are committed (da0528e, e8db5f2, 0818d9e). No blocker is open. Publishing stays off (D-3), so nothing wrong reached users.

| Severity | Found | Fixed in this audit | Left open |
|---|---|---|---|
| Blocker | 0 | 0 | 0 |
| Major | 2 | 2 | 0 |
| Minor | 5 | 2 | 3 |

Top risks:
1. **The keys that carry the single-source map link were labelled `cross-checked*` (A3-M1, fixed).** D-44, the ACCURACY caveat `map-link-single-source` and the README all say that which family a restriction or star list belongs to rests on battlecatsinfo alone. The registry still labelled `stage_restrictions.stage_id`, `stage_maps.stage_family` and `stage_maps.map_index` `cross-checked*`, and `_columns` and the schemas carried that label to users and to bc-counters. They are now single-source; the README counts moved from 111 to 108 (`cross-checked*`) and 171 to 174 (single-source).
2. **A newer Map_option.csv layout would have been published silently (A3-M2, fixed).** With one extra cell inserted at index 2, the layout BCU has read since b0eeed9, the build and every validation gate passed and published `star_1_magnification_pct` as 0 for every map. The build now stops on any Map_option.csv line that does not have 17 cells.
3. **The family-to-map-number link stays single-source and thin for two families (A3-m4, open).** RB rests on one informative map and EX on two. bc-counters will build on it. BCU's own collection table agrees with all nine links, but D-44 is right that BCU does not tie its folder codes to the file families in code, so it does not count.

The data held up. 20 of 20 randomly drawn records (14 from the new tables or `star_code`) match the raw files. An independent count of `stage_restrictions` rows from the raw files gives 1,410 in every region, as published. The two committed battlecatsinfo check files were reproduced exactly.

## A3-1. Fresh clone: make verify and make ship-check

Method: `git clone` of the local repo into /home/claude/scratch/audit3-bc-dataset/, then `make verify` and `make ship-check` there.

| Commit | `make verify` | `make ship-check` |
|---|---|---|
| `eb96afa` (as handed over) | exit 0. ruff clean; registry schemas current; pytest 331 passed, 3 skipped (no golden cases; two template-only tests); validate_schemas ok (23 schemas, 76 files); dictionary current; claims ok (295 markers, 12 caveats); examples ok (4 commands); social preview ok. It prints 185 "producer is not used by any marker" warnings (A3-m5). | exit 0, "ready to ship" |
| `0818d9e` (after the fixes) | exit 0, 333 passed, 3 skipped; claims ok (297 markers, 12 caveats) | exit 0, "ready to ship" |

Real data, beyond `make verify`:
- My own blobless, sparse clone of https://github.com/fieryhenry/BCData at `ce139aac` (folders `14.7.0en`, `14.7.0kr`, `14.7.0tw`, `15.0.0jp`), with a hand-written fetch_manifest.json, built with `bc-dataset build`. Row counts equal the README in every region and table. `validate --state data/state` passed every gate.
- Two builds from that input were byte-identical (`diff -r`, no differences at all).
- `bc-dataset crosscheck --input` against my clone of battlecatsinfo at `4baf8c1b` reproduced registry/checks/battlecatsinfo_crosscheck.yml and battlecatsinfo_stage_crosscheck.yml exactly, including `map_links`.

## A3-2. Spec acceptance criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | `make verify` passes from a fresh clone using fixtures only | Met | Section A3-1 |
| 2 | Every clean column has a registry entry with sources and a status; the dictionary is generated from it | Met | A scratch script read the header of every CSV in my real build and the `ability` values of both ability tables: 0 columns or abilities without a registry entry. `bc-dataset schemas --check` and `tools/data_dictionary.py --check` pass |
| 3 | No raw unmapped numeric columns are published | Met | Same script; the `registry` gate passes on the real build |
| 4 | Output is deterministic and hash-verified | Met for one fetch | Byte-identical builds; `release` writes SHA-256 per zip into LATEST.json |
| 5 | The release workflow runs against fixtures in a dry-run mode and produces the assets locally | Met locally | `make fixtures-run` packages `en-0.1.0` and `jp-0.1.1` |
| 6 | Every README number is produced by `make claims` | Partly met | `tools/claims.py --lint-numbers`: two new loose output numbers ("9 families", "9 of the 18 stage families") were fixed (A3-m2). The older loose numbers (exit codes, "30 seconds", "20-row samples", "`unit_id` 0", licence versions) remain, as left by D-39 |
| 7 | The final report lists confirmed, single-source and unknown counts per column group | Met | docs/STAGE2_REPORT.md, "Increment 2", with claim markers per table; the markers moved with A3-M1 |

Spec section 8 also asks for per-column value-range checks. The new tables have schema minimums (0) but no range or changed-share gate (A3-m3).

## A3-3. Twenty random records, re-derived by hand

Method:
- Seed `20261102`, Python `random.Random(seed)`, script /home/claude/scratch/audit3-bc-dataset/scripts/sample.py. Plan: 4 `stage_restrictions`, 3 `stage_maps`, 1 `unit_groups`, 1 `unit_group_members`, 3 `enemy_abilities`, 1 `enemies` row with a non-zero `star_code`, 1 `enemies` row drawn from all, then one row each of `unit_form_stats`, `unit_form_abilities`, `enemy_stats`, `stages`, `stage_spawns` and `names`: 14 of 20 from the new tables or `star_code`. Each draw picks a region with `rng.choice` over the sorted codes, then a row with `rng.randrange` over that region's CSV in my build from `ce139aac`.
- Each value was read from the raw files with index meanings from my own reading of BCU at `8920447e` (Limit.java lines 17 to 42, PackData.java lines 118 to 130, DataEnemy.java lines 25 to 200, DataUnit.java lines 25 to 75, Stage.java lines 196 to 253) and, for Map_option.csv, BCU at `c84cc611` (MapColc.java lines 103 to 115). The family to map-number link is the one in registry/stage_families.yml (D-44); BCU's collection table (MapColc.java lines 52 to 70) gives the same numbers for all nine families.

| # | Region | Table | Key | Raw source | Result |
|---|---|---|---|---|---|
| 1 | en | stage_restrictions | RN-041-00, rule 0 | Stage_option.csv `41,3,-1,6,0,0,0,0,0,`; 6 files stageRN041_* | star_level 4, whole map, rarity_mask 6, other limits empty: match |
| 2 | jp | stage_restrictions | RA-053-07, rule 0 | `24053,0,-1,0,1,0,0,0,0,`; stageRA053_07.csv exists | star_level 1, deploy_limit 1: match |
| 3 | tw | stage_restrictions | RA-025-09, rule 0 | `24025,0,-1,0,10,0,0,0,0,` | star_level 1, deploy_limit 10: match |
| 4 | jp | stage_restrictions | RNA-002-05, rule 0 | `13002,3,-1,6,0,0,0,0,0,` | star_level 4, rarity_mask 6: match |
| 5 | tw | stage_maps | RC 190 | Map_option.csv `2190,1,100,150,200,300,...` | star_count 1, star 1 100, stars 2 to 4 empty: match |
| 6 | jp | stage_maps | RS 226 | `1226,1,100,150,200,300,...` | star_count 1, 100: match |
| 7 | tw | stage_maps | RS 60 | `1060,3,100,150,200,300,...` | star_count 3, 100/150/200, star 4 empty: match |
| 8 | jp | unit_groups | 9 | Charagroup.csv `9,stage_restriction_charagroup_9,0,0` | allow: match |
| 9 | en | unit_group_members | group 1, unit 254 | `1,...,0,249,250,...,254,...` | member: match |
| 10 | en | enemy_abilities | 730 knockback | t_unit.csv row 730, cell 20 = 100 | chance 100: match |
| 11 | en | enemy_abilities | 582 surge_immune | cell 85 = 1 | present: match |
| 12 | en | enemy_abilities | 83 wave | cells 27, 28 = 15, 7; cell 86 = 0 (not mini-wave) | chance 15, level 7: match |
| 13 | tw | enemies | 417 | cell 69 = 1, cell 18 = 1 | star_code 1, trait_alien: match |
| 14 | en | enemies | 440 | cell 69 = 0; cells 10, 13, 14, 17, 18, 19 = 1 | star_code 0 and all 15 traits: match |
| 15 | en | unit_form_stats | 336 form 0 | unit337.csv row 1 | all 26 values (tba 110 x2, recharge 2000 x2, attack 2 = cell 59, alien and zombie targets): match |
| 16 | en | unit_form_abilities | 363 form 0 knockback | unit364.csv row 1, cell 24 = 50 | match |
| 17 | tw | enemy_stats | 127 | t_unit.csv row 127 | all 15 values: match |
| 18 | kr | stages | RS-396-00 | stageRS396_00.csv line 2 `4200,2000,1,1,1015,4,0,...` | width, base hp, max enemies, no base enemy, no time limit: match |
| 19 | jp | stage_spawns | RSR-013-03 line 1 | `49,1,80,1,1,100,3,3,0,300` | enemy 47, count 1, times x2, trigger 100, layers 3/3, magnification 300 both: match |
| 20 | kr | names | RCA-012-05 | StageName_RCA_ko.csv line 13, field 6 | "대결! PART.6": match |

20 of 20 match. One side observation backs the 0-based unit IDs in Charagroup.csv (D-6): group 9's only member is 0, which would not be a unit under a 1-based reading.

Whole-table check: /home/claude/scratch/audit3-bc-dataset/scripts/rules.py counts, from the raw files alone, one row per Stage_option.csv rule of the nine linked collections and per stage file it applies to: 1,410 in each region, equal to the published tables.

## A3-4. Headline claims, with the analyst choices varied

| Claim (README) | Choices it depends on | Varied how | Survives? |
|---|---|---|---|
| Row counts per table and region | The fetch, the file-name pattern, the link | Rebuilt from my own clone; recounted restrictions independently | Yes |
| Label counts (`cross-checked*` 111, single-source 171) | Which columns rest on the map link | Applied D-44's own statement to the key columns | **No.** 108 and 174 after A3-M1 |
| Stage restrictions and star levels for the 9 linked families, which hold every rule outside the main chapters (D-43) | Collections 3 and 22 are main chapters | Counted Stage_option.csv by collection: only 3 (129 rules) and 22 (144) are unlinked in EN. BCU Limit.java lines 20 to 26 maps 22000 to 22002 to main-chapter maps 3015 to 3017 | Yes |
| The nine links themselves (D-44) | Candidate rule, at least 1 informative map, at least 90% of maps agreeing | Informative at least 3: EX (2) and RB (1) drop out. Share 100%: RC (261 of 263) and RS (410 of 412) drop out. Compared with BCU's collection table: all nine agree, and the nine unlinked families map to collections with no Stage_option.csv rules | Holds under the recorded rule; sensitive to it (A3-m4) |
| Rules agree 100.0% per column on 304 rules; star levels 99.6% to 100.0% | That agreement is evidence | The link is chosen as the map numbers where these same rows agree with battlecatsinfo, and battlecatsinfo stores the raw rule cells as they are | Evidence for the cell reading only, not for the link (A3-m1, fixed in the README) |
| Star columns read from cell 2 on (D-45) | The file layout | BCU b0eeed9 moved every index by one; the 14.7.0 and 15.0.0 files have 17 cells per line and a header naming cell 2 `星1倍率` | Yes for these files. A newer layout passed every gate (A3-M2, fixed) |
| Enemy abilities 100.0% presence and parameters | Presence rules, the wave and surge selector cells (86, 102) | Read BCU DataEnemy.java for every index; checked that warp's two distances are equal for all 21 warp enemies (EN and JP), as D-47 says | Yes, with the D-41 asterisk |
| Unit and enemy stat agreement, stage pairing 5,097 and 5,065 | battlecatsinfo commit, ID scheme | Reproduced from scratch; varied in audits 1 and 2 | Yes |

## A3-5. Legal and content sweep

- Assets: none. Tracked file types are csv, json, py, md, yml, a few txt and tsv (SYNTHETIC fixtures), one png (the social preview). No raw game file is committed; every `samples/` CSV has at most 20 rows. The largest file is registry/columns.yml (316 KB, allowed by exact path under D-52; quoted source lines, no data dump).
- New text from upstream: Japanese header lines of Stage_option.csv, Map_option.csv and Charagroup.csv quoted in the registry, and battlecatsinfo's family labels (MIT). Names and column headers only, no descriptions.
- Secrets and personal data: none found (`git grep` for tokens, keys, private keys, password assignments, the maintainer's personal email address and employer).
- Commit author: all 39 commits at `eb96afa`, and the three audit commits, use `Andrew Morrissey <77601626+ASM-21@users.noreply.github.com>` as author and committer.
- Non-affiliation text: verbatim in README.md and NOTICE. docs/TAKEDOWN.md: present and plain.
- NOTICE: BCData (both), BCU (with the extra `c84cc611` citation, D-45), nyanko, battlecatsinfo, the wiki, PONOS game data, the font, Python packages, each with a licence status.
- Copying check against the upstreams named in docs/RECON.md:
  - `build.stage_rows` against BCU Stage.java lines 196 to 253: the same rules (minus 2, x2, the swap, the default magnification, the base line), as they must be, but a different structure: registry-driven cell reading, named variables, no `SCDef` arrays, no reverse ordering. Not copied.
  - `build.stage_restriction_rows` against BCU Limit.java and Stage.getLim: BCU stores rules on map objects and filters at use time; this repo expands rules to stage rows with a position index. Not copied.
  - `crosscheck.map_links`: no upstream counterpart. Original.

## A3-6. Statuses against their evidence, and the decisions D-41 to D-52

- verified-in-game: 0 claimed, tests/golden/ holds only README.md. Consistent.
- cross-checked (no asterisk): 0. Consistent.
- `cross-checked*`: every entry cites both counted sources (`bcu`, `battlecatsinfo_xcheck`), and the loader recomputes the label and the asterisk (tests/test_registry.py). The shared origin is exactly what the asterisk declares (D-41): battlecatsinfo reads the same raw files and its independence from BCU is not shown. That is not a new finding.
- Against the rule's intent: three keys whose value is the single-source link were `cross-checked*` (A3-M1). Their own registry notes said "single-source". Fixed.
- **D-44 (link on battlecatsinfo alone):** the conclusion, single-source, is sound. The evidence reproduces exactly. BCU's `idmap` (MapColc.java lines 52 to 70) gives the same nine numbers, but its keys are BCU's asset folder codes, and only folder N is tied to stageRN files in code (line 93); for RNA (BCU "A", 13) and RA (BCU "RA", 24) the codes do not follow the file names. So BCU agrees but does not count. The defect was that the labels did not follow D-44.
- **D-45 (BCU at c84cc611):** sound. `git log` of BCU shows c84cc611 ("support 15.1", 2026-01-13) is the parent of b0eeed9 ("fix stage data parsing"), whose diff moves the star list from `strs[2 + i]` to `strs[3 + i]` and adds an abyss flag at cell 2. The files at `ce139aac` have 17 cells per line and the header `stageID,星解放,星1倍率,...`. NOTICE and the registry record the second pin. Missing piece: nothing enforced the layout (A3-M2).
- D-46 to D-52: checked where they make factual claims (collections 3 and 22, group types 0 and 2 with type 3 left out, star_code 0 to 4, warp distances equal, row counts). No contradiction found.
- Post-audit relabel `96f3120..04eb5bc`: `_columns` carries `independence_unproven` and `verification_shown`; every `cross-checked` entry has the asterisk; schema descriptions and the dictionary show it.

## A3-7. Docs

- `make examples` runs all 4 console examples. `make claims` writes 297 markers; `--lint-numbers` passes as warnings only.
- Absolute words: "accurate" appears only in the heading "How accurate it is"; "verified" only in label names and "not verified"; "complete" only as a section heading in ACCURACY. Scoped.
- ID_SCHEME's "none of them has a Stage_option.csv rule" was confirmed (A3-4). The README's "no stage restrictions or star levels for 9 of the 18 families" implied missing restrictions; reworded (A3-m2).

## A3-8. CLI

No site. `bc-dataset --help` and each subcommand's help show examples and exit codes. Error paths: missing input (exit 2, what, why, what to do), missing build folder for `validate` and `release` (exit 2), Forgejo source (exit 3, D-2, D-38), unknown subcommand (argparse, exit 2), `golden` with no cases (exit 0, says how to record one). The new layout error (A3-M2) prints the same three-part message with exit 2. No stack traces.

## A3 findings

### Blocker

None.

### Major

**A3-M1. Keys that carry the single-source map link were labelled cross-checked\*. Fixed in e8db5f2.**
- Evidence: registry/columns.yml at `eb96afa` had `verification: cross-checked`, `independence_unproven: true` for `stage_restrictions.stage_id` (its note: "so this key is single-source"), `stage_maps.stage_family` and `stage_maps.map_index` (its note: "The link from a family to its collection number is single-source"). D-44 says "Label: single-source"; ACCURACY's caveat says these keys "are single-source"; the README says the family "rests on battlecatsinfo alone". `_columns`, the schemas and the data dictionary showed `cross-checked*`, which is what bc-counters reads.
- Why it passed: the loader only checks that a label is not higher than the cited source ids allow; the entries cite BCU for the arithmetic (collection x 1,000 + map) and battlecatsinfo for the link.
- Reproduce: `grep -n -A3 "name: stage_id" registry/columns.yml` at `eb96afa`, then read D-44.
- Fix: the three entries are single-source, with notes; ACCURACY row corrected; schemas, dictionary, samples' `_versions`, LATEST.json and claims regenerated (README: 108 and 174). Test `test_keys_that_rest_on_the_map_link_are_single_source`.

**A3-M2. A newer Map_option.csv layout passed every gate with wrong star values. Fixed in da0528e.**
- Evidence: a copy of `14.7.0en` with one cell inserted at index 2 of every Map_option.csv line (BCU b0eeed9's layout) built with exit 0 and passed `validate --state data/state`; `stage_maps.csv` showed `star_1_magnification_pct` 0 for every map. The live upstream (Forgejo, D-2) is past 15.1, so this would bite the first build from newer data.
- Reproduce: /home/claude/scratch/audit3-bc-dataset/layouttest (made by a 10-line script in this audit), `bc-dataset build --input layouttest --out x --state data/state`.
- Fix: `MAP_OPTION_CELLS = 17` in src/bc_dataset/build.py; the build stops with exit 2 and names D-45 when a line has another count. MAINTAINING notes it. Test `test_a_newer_map_option_layout_fails_the_build`, which fails on the old code.

### Minor

**A3-m1. The README offered the rule and star agreement as evidence without saying it cannot back the link. Fixed in 0818d9e.** The link rule picks the map number where Stage_option.csv rules and star lists equal battlecatsinfo's map rows, so the published agreement (100.0% on 304 rules, 99.6% to 100.0% on stars) is high partly by construction, like the per-line spawn figure in audit 2 (A2-m3). The README now says these figures show the cells were read right, not the link.

**A3-m2. Loose numbers and a misleading line in the README. Fixed in 0818d9e.** "9 families" and "9 of the 18 stage families" were not claim markers, and "no stage restrictions or star levels for 9 of the 18 stage families" suggested restrictions were missing; those families have no Stage_option.csv rules in these files. Both counts are claim markers now (new producer `links-<region>-unknown-count`), and the line says what is missing. Covered by `make verify` (claims check).

**A3-m3. No value-range or changed-share gate on the new tables. Open.** Spec section 8 asks for per-column range checks. `stage_maps` star values have a schema minimum of 0, and the fingerprint gate covers only units, unit_form_stats and enemy_stats. A3-M2's guard closes the known layout case, not a mislabelled index in general. Left open because setting thresholds is a design choice that belongs with A2-m4 and OQ-22 (D-42); recommended: add `stage_maps`, `stage_restrictions` and `enemy_abilities` to that plan.

**A3-m4. Two of the nine links rest on very few informative maps. Open.** RB on 1 map, EX on 2 (`map_links`). Under a stricter but reasonable rule (at least 3 informative maps) both drop out; under a 100% share rule RC and RS drop out. Everything else in the link evidence is consistent, and BCU's collection table agrees with all nine. Left open: the rule is a recorded analyst choice (D-44) and the label is now single-source. A human check (below) would settle it.

**A3-m5. 185 unused claim producers print a warning on every `make verify`. Open.** The per-region cross-check producers for columns no doc quotes. Harmless, but the noise hides real warnings. Left open as cosmetic; prune or silence in a later session.

## A3 fixes

| Finding | Commit | Test |
|---|---|---|
| A3-M2 Map_option.csv layout guard | da0528e | tests/test_stage_options.py::test_a_newer_map_option_layout_fails_the_build |
| A3-M1 link keys single-source; counts 108 and 174 | e8db5f2 | tests/test_stage_options.py::test_keys_that_rest_on_the_map_link_are_single_source |
| A3-m1, A3-m2 README wording and claim markers | 0818d9e | claims check in `make verify` |

After the fixes, `make verify` (333 passed, 3 skipped) and `make ship-check` pass from a fresh clone of `0818d9e`.

## Needs a browser or a human

The wiki and the game were out of reach. Each check below compares this dataset with the Miraheze wiki (or the game) and settles part of the link (A3-m4) or a new column.
1. **RN map 41, Legendary Stories (EN 14.7.0).** Stages "Cubist Crimes" to "Atrocious Deco" (`RN-041-00` to `-05`). This dataset says: at 4 stars (crowns) only, a rarity restriction with mask 6, whole map. Compare with the restriction the wiki or game shows for those stages at 4 crowns, and at 1 to 3 crowns (none expected).
2. **RA map 53, Gauntlets (JP map name 決闘チャレンジ; EN "Duel on the Prarie" stages).** This dataset says: deploy limit 1 at 1 star, every stage. Compare.
3. **RB (Catamin Stages), the family whose link rests on one informative map.** Its only rule: `RB-016-00`, at 1 star, rarity mask 49 (EN `stage_restrictions`). Compare with the wiki's restriction for that Catamin stage.
4. **RS map 60 (EN), Valentine vs White Day (old).** This dataset says 3 star levels at 100%, 150%, 200%. Compare with the wiki's crown magnifications.
5. **Unit group 9 (allow list with only `unit_id` 0, the Cat) and group 1 (allow, 10 units from 249).** Group 9 is used by `RC-209-00`, group 1 by `RC-078-00` and following (EN). Compare the wiki's restriction text for those stages.
6. **Enemy 417 (`star_code` 1, alien).** Check on the wiki that this enemy is a starred alien.
7. **Andrew's decision:** whether bc-counters may key restriction logic on a single-source link (STAGE2_REPORT, Increment 2, section 5), now that the labels say so.

## How to reproduce this audit's data checks

All in /home/claude/scratch/audit3-bc-dataset/ (scratch, not committed):
- `up/bcdata` (BCData at `ce139aac`, sparse), `up/bcu` (BCU, blobless, checked out at `8920447e`), `up/bci` (battlecatsinfo at `4baf8c1b`).
- `input/fetch_manifest.json` points `bc-dataset build` at `up/bcdata`; `tables/` is the build.
- `scripts/sample.py` (seed 20261102) wrote `sample.jsonl`; `scripts/trow.py` prints t_unit.csv cells; `scripts/rules.py` recounts `stage_restrictions` rows from raw.
- `layouttest/` is the shifted Map_option.csv case for A3-M2.
- `xc.yml` and `xcs.yml` are the reproduced check files (equal to the committed ones).

## Post-audit changes (2026-11-05)

Made after this audit, on battlecatsinfo's answer and Andrew's rule of 2026-10-31. Not audited.

| Commit | Change |
|---|---|
| 674a086 | D-53: battlecatsinfo's main developer wrote on https://github.com/battlecatsinfo/battlecatsinfo.github.io/issues/50 that "most of the formulas were indeed referenced from the Battle Cats Ulimate project", so its agreement is a consistency check, not a second source. `verification_rule.independent_sources` lists `bcu` only and `battlecatsinfo_xcheck` moves to `consistency_checks` (registry schema 1.1.0). All 108 cross-checked\* entries are single-source with `independence_unproven` false; counts now cross-checked\* 0, single-source 282. Nothing became verified-in-game. Table schema 1.3.1 (description text only); samples, `_columns`, LATEST.json, README, ACCURACY, HOW_COLUMNS, ID_SCHEME, NOTICE (中文網), CHANGELOG updated; check files unchanged |
| f4ff6ec | D-54 to D-56: wiki sample of 2026-11-06 recorded (registry/checks/wiki_sample_*.csv; 0 values differ); `wiki_sample` counts as a second source with the asterisk; 20 columns cross-checked\*, 262 single-source; stage spawn rule D-55 is a decision for Andrew; attack cooldown convention and wiki enemy numbering documented. Not audited |
| 1d3b593 | D-58, D-59: `fetch --source forgejo` (git only) and `survey`. Not audited |
| 62d9142 | D-60: form count from nyankoPictureBookData.csv; wiki form count cases; HUMAN_VERIFICATION step 3. Not audited |
| cc246fe | D-61, D-62: placeholder unit files left out (a decision for Andrew); steps 9 and 15 (in part). Not audited |
| 7be7040 | D-57: BCData credit and licence evidence; docs/LIVE_DATA.md. Not audited |
| 2691081 | Wiki enemy numbering reworded; D-55 confirmed by Andrew. Not audited |
| 0e28022 | D-63, D-64: Map_option.csv read by its header row (layouts of 14.7.0 to 15.7.2); `build --folder`. Not audited |
| 1fb7962 | D-65: wiki results folded in; settles audit 2's "Needs a browser or a human" item 1 (the 13 Labyrinth stages are real). Not audited |
| 9d8aafd | D-66, D-67: the stat file's rows bound the form count (`forms_beyond_stat_file`, state schema 1.3.0); placeholders compared by listed forms (jp 15.7.2 unit 740); every item of the live battlecatsinfo comparison below 100% explained; RND's map link; the live check files committed. Not audited |
| 9206346 | D-68: the repo moves to the live data. The final build job's repo.patch (run 43124596021 at 9d8aafd; Forgejo 8644713) applied unchanged: LATEST.json (en, kr and tw 15.6.1, jp 15.7.2; published: false), samples/, data/state/, the two battlecatsinfo check files. Claims and docs follow; wiki form count rows for the live versions (Heracrist stays open); the scheduled build asks and fetches from Forgejo (`upstream --source forgejo`, new). Redone on 2026-11-19 after a workspace reset (first made 2026-11-15). Not audited |

# Audit 2: increment

Audit date: 2026-10-30 to 2026-10-31. Run by a fresh session that did not build this repo or its increment. Audited: the whole repo at `0826af2`, with weight on the Stage 2 increment `11d0a55..0826af2` (tables `stages` and `stage_spawns`, stage names in `names`, the recorded source rule D-29, and the fixes claimed for the first audit's findings). Every "done", "verified", "accurate" and "passes" claim was treated as unverified. docs/DECISIONS.md, docs/PROGRESS.md and the first audit below were read only after the checks in sections 1 to 5 were done.

## Summary

**Verdict: ship after the listed fixes.** Both fixes are committed (bd23848, 8b498f6). No blocker is open. Publishing stays off (D-3), so the dropped stages never reached users.

| Severity | Found | Fixed in this audit | Left open |
|---|---|---|---|
| Blocker | 0 | 0 | 0 |
| Major | 1 | 1 | 0 |
| Minor | 5 | 1 | 4 |

Top risks:
1. **Stages were silently dropped (A2-M1, fixed).** 13 stage files per region (`stageL000_100.csv` to `stageL000_112.csv`, 103 spawn lines) did not match the file-name pattern, so they were left out with no error. The README row counts and the completeness statement in docs/ACCURACY.md were wrong. The build now fails on any stage file of a published family whose name it cannot read.
2. **No gate catches a mislabelled stage column on real data (A2-m4).** A swapped pair of stage columns fails the fixture tests, but a real build with the same registry error passes every validation gate.
3. **`cross-checked` still means "BCU and battlecatsinfo read the same raw files the same way" (A2-m5).** That is the rule Andrew set (D-29), and the README caveat says so. No column has been checked against the wiki or the game.

The stage data itself held up. An independent re-reading of every stage file in all four regions, written from BCU's Stage.java and not importing this repo, matched the fixed build on every value of every row (0 differences on 5,025 EN, 5,102 JP and 5,025 KR and TW stages). All 20 randomly chosen records matched the raw files.

## A2-1. Fresh clone: make verify and make ship-check

Method: `git clone` of the local repo into a scratch folder, then `make verify` and `make ship-check` there (uv 0.11, uv.lock, node 22).

| Commit | `make verify` | `make ship-check` |
|---|---|---|
| `0826af2` (as handed over) | exit 0. ruff clean; registry schemas current; pytest 274 passed, 3 skipped (no golden cases; two template-only tests); validate_schemas ok (16 schemas, 43 files; warning that `tests/golden/*.yml` matches nothing); dictionary current; claims ok (150 markers, 9 caveats); examples ok (4 commands); social preview ok. It prints 137 "producer is not used by any marker" warnings. | exit 0, "ready to ship" |
| `8b498f6` (after the fixes) | exit 0, 276 passed, 3 skipped; otherwise the same | exit 0 |

Real data, beyond `make verify`:
- `bc-dataset fetch --source github-mirror --commit ce139aac` (and `--commit HEAD`, which resolves to the same commit) worked: one sparse, blobless clone.
- At `0826af2`, `bc-dataset build` reproduced the README row counts exactly, and `validate --state data/state` passed every gate. That is how the dropped stages went unnoticed: the counts were consistent with the code, not with the files.
- Two builds from one fetch were byte-identical (`diff -r`). `samples` and `save-state` from a fresh build changed only `_versions.retrieved_utc`, and 0 state files.
- `bc-dataset crosscheck` against battlecatsinfo at `4baf8c1b` reproduced both committed check files exactly, apart from the retrieval time.

## A2-2. Spec acceptance criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | `make verify` passes from a fresh clone using fixtures only | Met | Section A2-1 |
| 2 | Every clean column has a registry entry with sources and a status; the dictionary is generated from it | Met | `bc-dataset schemas --check`, `tools/data_dictionary.py --check`, the `registry` gate on the real build, tests/test_registry.py. All 29 columns of `stages` and `stage_spawns`, and `names.stage_id`, have entries with line-level citations |
| 3 | No raw unmapped numeric columns are published | Met | `registry` gate on the real build; stage indices not read (castle line, index 10 of spawn lines and others) are under `not_published` |
| 4 | Output is deterministic and hash-verified | Met for one fetch | Byte-identical builds; zip hashes include the retrieval time (known since the first audit, M2) |
| 5 | The release workflow runs against fixtures in a dry-run mode and produces the assets locally | Met locally | `make fixtures-run` packages both fixture regions. build.yml now has a `fixtures-dry-run` job (read-only permissions). It has not run in Actions |
| 6 | Every README number is produced by `make claims` | Partly met (unchanged) | `tools/claims.py --lint-numbers` still lists README numbers outside markers: exit codes, "30 seconds", "20-row samples", "`unit_id` 0", licence versions (first audit m4, left by D-39) |
| 7 | The final report lists confirmed, single-source and unknown counts per column group | Met | docs/STAGE2_REPORT.md, Increment section 2, with the new `stages` and `stage_spawns` rows |

Also checked against the spec:
- Section 4: `stages` (map, stage, base data; restrictions left out with a reason) and `stage_spawns` (enemy, magnification, timing, count, boss flag) are now built. The main chapters and the DM family are left out and the README says so at the top.
- Section 10, mislabel test, repeated on the new tables: swapping the raw indices of `stage_spawns.layer_front` and `layer_back` in a scratch clone fails `tests/test_stages.py::test_spawn_values`. On the real build the same registry passes `validate` (A2-m4).

## A2-3. Twenty random records, re-derived by hand

Method:
- Seed `20261030` with Python `random.Random(seed)`. The script draws 6 `stages` rows, 5 `stage_spawns` rows, 2 stage names, then one row each of `units`, `unit_forms`, `unit_form_stats`, `unit_form_abilities`, `enemies`, `enemy_stats` and a unit or enemy name: 13 of 20 from the increment. Each draw first picks a region with `rng.choice` over the sorted region codes, then a row with `rng.choice` from that region's CSV in the build at `0826af2`.
- Each value was read by hand from the raw BCData files at `ce139aac`, using index meanings from my own reading of BCU at `8920447e` (Stage.java lines 170 to 253, DataUnit.java, DataEnemy.java, PackData.java lines 220 to 270). For stage names, row m and field s of the region's StageName file.

| # | Region | Table | Key | Raw source | Result |
|---|---|---|---|---|---|
| 1 | jp | stages | RS-364-03 | stageRS364_03.csv line 2: 4400, 1000000, max 10, base 0, time 0 | match |
| 2 | kr | stages | RND-007-03 | stageRND007_03.csv line 2: 6000, 1350000, max 99 | match |
| 3 | en | stages | RS-268-01 | line 2: 6000, 600000, max 8 | match |
| 4 | kr | stages | RC-258-00 | line 2: 4500, 22000, max 20 | match |
| 5 | en | stages | RN-007-02 | line 2: 4000, 280000, max 4 | match |
| 6 | kr | stages | RND-008-03 | line 2: 3000, 1000000, max 20 | match |
| 7 | jp | stage_spawns | RS-294-00 line 0 | `23,1,13500,1,1,100,0,9,0,100`: enemy 21, first 27000 frames, respawn 2 and 2 | match |
| 8 | jp | stage_spawns | RA-065-06 line 12 | file line 15 `414,2,1250,50,100,99,7,9,0,136,0,0,1`: enemy 412, magnification 136 (index 11 is 0), first spawn after trigger | match |
| 9 | en | stage_spawns | G-001-01 line 2 | `14,1,450,30,90,100,2,3,0,100`: enemy 12, 900, 60, 180, layers 2 and 3 | match |
| 10 | kr | stage_spawns | RA-056-05 line 2 | `10,2,150,50,50,100,0,6,0,2310`: magnification 2310 | match |
| 11 | kr | stage_spawns | RV-010-12 line 4 | `53,0,1,300,300,99,0,6,0,100`: enemy 51, unlimited count, trigger 99 | match |
| 12 | tw | names | stage RV-003-05 | StageName_RV_tw.csv row 3, field 5: 6樓 | match |
| 13 | tw | names | stage RN-038-04 | StageName_RN_tw.csv row 38, field 4 | match |
| 14 | en | units | unit 56 | unitbuy line 57 (index 13 = 2, 50 = 50, 51 = 80, index 23 = 15057 so true form), unitlevel line 57; form_count 3 | match |
| 15 | tw | unit_forms | unit 526, form 1 | unit527.csv; no true form fields and the third name repeats the second, so 2 forms | match |
| 16 | tw | unit_form_stats | unit 809, form 1 | unit810.csv row 2: hp 800, tba 15 x2, recharge 195 x2, foreswing 18, metal target (index 18) | match |
| 17 | jp | unit_form_abilities | unit 790, form 0, freeze | unit791.csv row 1, index 25 = 50, index 26 = 90 | match |
| 18 | jp | enemies | enemy 310 | t_unit.csv row 310: index 19 = 1 (zombie); trait indices 10, 13 to 18, 48, 71, 72, 93, 94, 101, 104 are 0 | match |
| 19 | tw | enemy_stats | enemy 568 | t_unit.csv row 568: 90, 3, 5, 8, tba 20 x2, 110, money 15, foreswing 8 | match |
| 20 | jp | names | unit 834, form 1 | Unit_Explanation835_ja.csv line 2: グリーンにゃんこ (line 3 repeats it, so form 2 has no name) | match |

Result: 20 of 20 match on every value. In addition, a separate script (BCU's reading of stage files, written for this audit, not importing the repo) re-read every stage file of the 18 published families in all four regions and compared every column of `stages` and `stage_spawns`. At `0826af2` it found 0 value differences but 13 missing stages and 103 missing spawn lines per region (A2-M1). After the fix: 0 differences and 0 missing rows.

As in the first audit, these checks show that the tables match the raw files as BCU reads them, not that BCU's meanings are right in the game.

## A2-4. Headline claims, with the analyst choices varied

| README claim | Choice it depends on | Variation tried | Survives? |
|---|---|---|---|
| `stages` 5,012 EN / 5,089 JP, `stage_spawns` 48,940 / 49,718 | Which stage files are read | Read every file of the 18 families with BCU's file-name rule (`split("_")`, any number of digits) | **No.** 13 stages and 103 lines more per region. Fixed (A2-M1); the README now gives 5,025 / 5,102 and 49,043 / 49,821 |
| Same | Which families count as "map-based" | Add DM (49 files in EN) | No, by design: DM is left out and the README and ID_SCHEME say why |
| Same | Where a stage's spawn list ends (first line not starting with a digit, or starting with `0,`) | Compare with battlecatsinfo's enemy lists | Yes. In EN 5,011 of 5,017 paired stages have the same enemy list; none of the 6 (EN) or 32 (JP) differing stages is a shorter or longer prefix, so the stop rule is not what differs |
| "5,097 stages were paired with battlecatsinfo" (JP, after the fix) | Family to category pairing by majority vote | Read the per-family vote shares | Yes. The weakest families are RR (35 of 40 JP stages vote for the category) and RC (766 of 783); every other family is above 97% |
| "Agreement per spawn column is 100.0%" on 49,431 JP lines | Only stages whose enemy lists match are compared | Count the lines of the 32 non-matching JP stages as mismatches | **Only as scoped.** It becomes about 99.2% (49,431 of 49,821). The README states the scope. The `enemy_id` column agrees by construction (A2-m3) |
| Same | Swap rule (index 5 above 100 with magnification 100, outside timed stages) | Never swap; or also swap in timed stages | Yes. The rule changes 11 lines in EN and in JP; swapping in timed stages too would change 589 EN and 669 JP lines, and battlecatsinfo's values agree with the published rule on every compared line |
| Same | `max_enemies` compared after BCU's cap of 50 | Compare the raw value | Yes. 8 stages in EN and in JP hold more than 50; agreement stays above 99.8% |
| cross-checked 53, single-source 144 | D-29: BCU and battlecatsinfo's value agreement count | Also treat battlecatsinfo as sharing BCU's origin (both read the same raw files) | **No, under the strict reading.** All 53 become single-source. The README caveat `xcheck-independence` says what the label means, and Andrew set the rule (A2-m5) |
| Quickstart outputs (Cat 100 / 8 / 140; enemy 18 at 99999 hp) | Sample files | Read `unit001.csv` and `t_unit.csv` line 21 | Yes |
| Unit and enemy counts and the unit stat agreement | Same as the first audit | Rebuilt; numbers unchanged by the increment | Same result as the first audit (section 4 below) |

## A2-5. Legal and content sweep

| Check | Result |
|---|---|
| Sprites, icons, audio, archives | None tracked. The only image is `.github/social-preview.png` |
| Raw data dumps | None. Stage data is committed only as 20-row samples and two check files of agreement counts with a few example keys. No raw stage line is committed |
| In-game text | Stage names are names only; the longest EN stage name is 39 characters. No description or story text |
| Secrets, personal data | None found (`git grep` for token, key and password patterns; only example.invalid and noreply addresses). No employer affiliation |
| Commit authors | All 28 commits, including this audit's: `Andrew Morrissey <77601626+ASM-21@users.noreply.github.com>` |
| Non-affiliation text | Verbatim in README.md, NOTICE, docs/TAKEDOWN.md and the release notes in build.yml |
| docs/TAKEDOWN.md | Present and plain |
| NOTICE | Lists BCData (both hosts), BCU, nyanko (understanding only, D-29), battlecatsinfo (MIT, now including stage.tsv, map.tsv and the reading of template/js/stage.js), the wiki and PONOS |
| Action SHAs | `actions/checkout` v7.0.1, `actions/setup-python` v7.0.0 and `astral-sh/setup-uv` v10.3.0 resolve to the pinned SHAs (`git ls-remote`) |
| Copied code | None found. The three most complex new functions were compared with their upstreams: `build.stage_rows` with BCU Stage.java lines 198 to 253 (same rules, which the format forces, but a registry-driven loop over dicts instead of fixed array slots, and no reversal of the line order); `rawio.stage_lines` with the same BCU loop (same two stop conditions, different structure); `crosscheck._bci_line` with battlecatsinfo `template/js/stage.js` lines 1339 to 1416 (display code that builds table cells; the repo's function parses the same fields into a dict, nothing shared beyond the field order) |

## A2-6. Statuses against their evidence, and the first audit's findings

Read after sections A2-1 to A2-5: docs/DECISIONS.md (D-29 to D-40), docs/PROGRESS.md and the first audit.

- **verified-in-game: 0.** tests/golden/ holds only README.md. Consistent.
- **cross-checked: 53.** Recomputed from registry/columns.yml: every one of the 53 has a BCU citation and a battlecatsinfo value-agreement source in registry/checks/. None rests on nyanko. `registry.load()` refuses a label above the rule (`test_a_label_above_the_rule_is_refused`). Shared origin: both readings rest on the same raw game files, which the caveat states (A2-m5).
- **Stage cross-checked columns.** `layer_front`, `layer_back`, `time_limit_min`, `first_spawn_after_trigger` and `names.stage_id` are single-source, which matches their sources (battlecatsinfo does not publish them).

Fixes the increment claims for the first audit's findings:

| First audit finding | Claimed fix | Re-check |
|---|---|---|
| M3 (nyanko counted as a source) | D-29, `verification_rule` in the registry | Holds. Counts recomputed as above |
| m1 (unnamed rows) | caveat `unnamed-rows` | Holds for units and enemies. Stage rows without a name are not mentioned (A2-m1) |
| m2 (nyanko wording) | D-31, docstring, ID_SCHEME | Holds |
| m5 (raw error does not name the file) | `_naming` in build.py | Holds: a bad cell in `unit002.csv` and in `stageRS000_00.csv` each gives "cannot build: <file>: cell N is not an integer", exit 2, no traceback |
| m6 (self-referential labels) | single-source under D-29 | Holds: the 8 generic ability columns and `names.name` are single-source |
| m8 (golden cases and old data) | D-37, caveat `golden-old-data` | Holds as written; exercised only through tests/test_golden.py, since no real case exists |
| m9 (silent golden command) | note and summary | Holds: "no golden cases in ...; nothing to compare", exit 0 |
| m10 (no fixtures mode in build.yml) | `fixtures-dry-run` job | Present, read-only. Not run in Actions |
| m3, m4, m7 | left, D-39 | Still open as recorded. The "producer not used" warnings grew from 119 to 137 |
| M1, M2 (first audit fixes) | tests | Still hold: `pip install .` then `bc-dataset schemas --check` works from a clone and gives a plain message outside one; `test_published_entry_is_not_overwritten_by_a_rebuild` passes |

Increment claims re-checked: D-32's statement that every stage whose base enemy raw value is 317 has the base enemy on its first line holds in all four regions (18 stages each, trigger 0). D-38's robots.txt capture is not in the repo and the host is blocked here, so it could not be re-checked (see "Needs a browser or a human").

## A2-7. Docs

- **Commands.** The 4 console examples run (`make examples`). The README install block (`git clone`, `pip install .`, `bc-dataset --help`) was run in a fresh virtual environment. The MAINTAINING.md "Rerun by hand" sequence (fetch, build, validate, release, samples, save-state, `make claims`) and the crosscheck command were run end to end; that is how the fix was rebuilt.
- **Numbers outside claim markers.** All stage counts and agreement figures in README, ACCURACY and STAGE2_REPORT are in markers and were rewritten by `make claims` after the fix. The remaining README numbers outside markers are the ones the first audit listed (m4).
- **Scope words.** "accurate", "complete" and "verified" appear only in headings, label definitions and scoped sentences. The one completeness statement about stages ("one `stages` row per stage file of the 18 published families") was false before the fix and is true after it.

## A2-8. CLI

- `bc-dataset --help` has 6 examples and the exit codes. Error paths tried: missing input folder (exit 2), missing build folder for validate (exit 2), unknown command (exit 2), Forgejo source (exit 3), a bad cell in a unit file and in a stage file (exit 2), running the installed CLI outside a clone (exit 2). All print "error / why / what to do" without a traceback.
- The Forgejo message still gave the Stage 1 reason that D-38 corrected (A2-m2, fixed).
- There is no site, so the phone-width, keyboard and network checks do not apply.

## A2 findings

### Blocker

None.

### Major

**A2-M1. Stages with a three-digit stage number were silently dropped. Fixed in bd23848.**
- Evidence: `rawio.STAGE_FILE_RE` required exactly 2 digits after the underscore. The L family has `stageL000_00.csv` to `stageL000_112.csv` in every region, so `L-000-100` to `L-000-112` (13 stages, 103 spawn lines) were missing from `stages` and `stage_spawns` with no warning. BCU reads the number with `Integer.parseInt`, and battlecatsinfo lists all 113 stages of its category 15. The README row counts and the ACCURACY completeness statement were wrong, and the `stage_id` schema pattern (`[0-9]{2}`) would have rejected the rows anyway.
- Reproduce: in a BCData checkout at `ce139aac`, `ls 14.7.0en/DataLocal | grep -E '^stageL000_[0-9]{3}\.csv$' | wc -l` gives 13; at `0826af2`, `grep -c '^en,14.7.0,L-000-1' build/tables/en-14.7.0/csv/stages.csv` gives 0.
- Fix: the stage number takes 2 or more digits; a stage file of a published family whose name does not fit the pattern now fails the build instead of being skipped; the schema pattern is `[0-9]{2,}`; registry meaning, ID_SCHEME and CHANGELOG updated. Outputs rebuilt from the same mirror commit: stages EN, KR and TW 5,012 to 5,025, JP 5,089 to 5,102; stage_spawns EN, KR and TW 48,940 to 49,043, JP 49,718 to 49,821. All 13 new stages pair with battlecatsinfo category 15 and agree on every compared value. The schema change only widens a pattern, so `schema_version` stays 1.1.0 (nothing has been released).
- Tests: `test_three_digit_stage_numbers_are_read` and `test_unexpected_stage_file_name_fails` in tests/test_stages.py (both fail on the old code).

### Minor

- **A2-m1. Stage rows without a name are not mentioned. Open.** `StageName_L_<lang>.csv` row 0 has 100 names, so `L-000-100` to `L-000-112` have no `names` row (battlecatsinfo names them from elsewhere). Six more maps have fewer names than stage files in EN (for example RA-074 has 0 names for 10 files, RNA-038 has 1 for 6). This is the same pattern as the unnamed units and enemies, but the `unnamed-rows` caveat speaks only of those. A one-sentence doc addition would cover it; no source in reach says where the missing names live, so none were added.
- **A2-m2. The Forgejo-disabled message gave the corrected reason. Fixed in 8b498f6.** The CLI error and the fetch.py docstring said robots.txt "appears to refuse automated fetches", which D-38 corrected. Test: `test_forgejo_is_disabled` now checks the wording.
- **A2-m3. The stage `enemy_id` agreement of 100% is circular. Open.** Spawn lines are compared only for stages whose enemy lists already match, so `enemy_id` cannot disagree there. The real evidence is the pairing rate (EN 5,011 of 5,017 stages, JP 5,065 of 5,097). The registry cites "enemy_id agreement" as the source; it should cite the pairing rate instead. Wording only.
- **A2-m4. No gate catches a registry error in a stage column on real data. Open (D-40).** Swapping `layer_front` and `layer_back` fails the fixture test but passes every gate on the real build: the changed-share gate does not cover stage tables (D-40), and the battlecatsinfo comparison is not a gate. For the cross-checked stage columns the comparison would show it if someone reran it; for the single-source ones nothing would. Adding a gate is new work.
- **A2-m5. `cross-checked` rests on two readings of the same raw files. Open, decided by Andrew (D-29).** BCU's index meaning and battlecatsinfo's tables both come from the game's own files. The agreement shows two independent readings agree, not that either matches the game. The README caveat `xcheck-independence` says this.

Carried from the first audit, still open: m4 (README numbers outside markers), m7 (range gates from observed distributions), and the `make verify` noise (now 137 "producer not used" warnings).

## A2 fixes

| Commit | Finding | Test |
|---|---|---|
| bd23848 | A2-M1: read three-digit stage numbers; fail on unreadable stage file names; widen the `stage_id` pattern; rebuild outputs, README and ACCURACY counts (via `make claims`), samples `_versions`, state, LATEST.json and the stage check file | tests/test_stages.py: `test_three_digit_stage_numbers_are_read`, `test_unexpected_stage_file_name_fails` |
| 8b498f6 | A2-m2: Forgejo message and docstring match D-38 | tests/test_cli.py: `test_forgejo_is_disabled` |
| this commit | This section; D-27 and PROGRESS note the new retrieval time (2026-10-30T21:02:13Z) of the rebuilt outputs | n/a |

The headline row counts for `stages` and `stage_spawns` changed in bd23848; the README and its claim markers were updated in the same commit.

## Needs a browser or a human

1. **Wiki check of the new L stages.** On the Miraheze wiki, open the "Underground Labyrinth" page, take the revision URL from "View history" (it contains `oldid=`), and check how many floors or stages the labyrinth had in EN 14.7, and whether the stages after B100F (the 13 raw files `stageL000_100.csv` to `_112.csv`, which battlecatsinfo names "B40/50/60F" and "B100F") are real stages. This tells whether they belong in `stages`. I could not form an exact revision URL from here.
2. **The robots.txt capture behind D-38.** The capture file is not in the repo and the host is blocked here; someone with the capture should confirm the SHA-256 recorded in RECON section 3b.
3. **Wiki sample checks** (docs/HUMAN_VERIFICATION.md steps 1, 2 and 4). The stage sheet `registry/checks/wiki_sample_stages.csv` (125 rows, 5 EN stages) was checked against the fixed build and its dataset values are correct; the wiki side is empty.
4. **Andrew:** A2-m4 (whether stage tables get a changed-share gate once update history exists, OQ-22) and A2-m1 (whether to document unnamed stage rows).

## How to reproduce this audit's data checks

1. `bc-dataset fetch --source github-mirror --dest <scratch>/fetch --commit ce139aac2d644ecca895e90fc1151f8f1729ae74`, then `build --input <scratch>/fetch --out <scratch>/tables --state <copy of data/state>` and `validate`.
2. For the 20 records: `random.Random(20261030)`; draw 6 `stages`, 5 `stage_spawns`, 2 stage `names`, then one each of `units`, `unit_forms`, `unit_form_stats`, `unit_form_abilities`, `enemies`, `enemy_stats` and a unit or enemy name; for each draw, `rng.choice(sorted(["en", "jp", "kr", "tw"]))` then `rng.choice(rows)` from that region's CSV (filtered by `entity_type` for names).
3. For the whole-table stage check: read each `stage<family><map>_<stage>.csv` of the 18 families with BCU Stage.java's rules (lines 170 to 253) and compare every column of `stages` and `stage_spawns`.
4. For the cross-check: `bc-dataset crosscheck --out <scratch>/tables --battlecatsinfo <battlecatsinfo at 4baf8c1b>/data --write <a> --write-stages <b>` and diff with registry/checks/.

## Post-audit changes (2026-10-31)

Made after this audit, on Andrew's decision of 2026-10-31 and the conservative defaults for the open items. Not audited.

| Commit | Change |
|---|---|
| 6d3ef62 | `cross-checked*` while independence is unproven (D-41): `independence_unproven` on every registry entry (true for all 53 entries resting on BCU plus battlecatsinfo), `_columns` fields `independence_unproven` and `verification_shown`, table schema 1.2.0, claims, docs |
| baf11f3 | A2-m1: stage rows without a name documented (caveat `unnamed-stage-rows`), counts recorded in the state summary (state schema 1.1.0) |
| 03718b0 | A2-m3: the evidence for stage `enemy_id` is the stage pairing rate, not the per-line figure |
| 61f9f4e | A2-m4: plan for a changed-share gate on stage tables recorded (OQ-22, docs/MAINTAINING.md, D-42) |
| 6d6bb47 | "Needs a browser or a human" item 2 settled: robots.txt capture hash confirmed (RECON section 3b) |

# Stage 3 audit: bc-dataset

Audit date: 2026-10-22 to 2026-10-23. Run by a fresh session that did not build this repo, following CLAUDE.md A12 and the Stage 3 prompt. Audited commit: `17e53266ed28a26d561f740e82436f2a8b1d763b` (Stage 2 complete). Every "done", "verified" and "passes" claim in the repo was treated as unverified and re-checked. docs/DECISIONS.md and docs/PROGRESS.md were read only after the checks in sections 2 to 6 below were done.

## Summary

**Verdict: ship after the listed fixes.** The fixes for the two major code defects are committed. One major item needs Andrew's decision before launch: whether `cross-checked` may rest on BCU and nyanko (finding M3). Publishing is off (D-3), so nothing wrong has reached users.

| Severity | Found | Fixed in this audit | Left open |
|---|---|---|---|
| Blocker | 0 | 0 | 0 |
| Major | 3 | 2 fixed, 1 partly (caveat added) | 1 (decision for Andrew) |
| Minor | 10 | 1 (docs caveat) | 9 |

Top risks:
1. **The `cross-checked` label is weaker than it looks (M3).** 134 of 167 items are `cross-checked` because BCU and nyanko read the same raw index. Their independence was never checked, and nyanko says parts of it were derived from the game, with a code comment that mentions the decompilation. If nyanko is set aside, 29 items keep a second reading (battlecatsinfo's numeric agreement) and the other 105 become `single-source`.
2. **Published hashes could have broken bcds.py (M2, fixed).** A rebuild of an already published tag wrote a new zip hash into LATEST.json, while the workflow kept the old asset.
3. **The documented install path did not work (M1, fixed).** After `pip install`, every pipeline command failed.
4. **Row counts are not "units in the game" (m1, m2).** Units and enemies without names (unreleased or placeholder) have full rows, and `unit_forms` counts depend on a derived rule. Both are now stated in the docs; the rule itself is Andrew's choice.

The data itself held up. All 20 randomly chosen rows re-derived by hand from the raw BCData files matched exactly, a fresh build from the pinned mirror commit reproduced every committed sample and state file, and the battlecatsinfo cross-check reproduced byte for byte.

## 1. Fresh clone: make verify and make ship-check

Method: `git clone` of the local repo into a scratch folder, then `make verify` and `make ship-check` there (uv 0.11 with uv.lock, node 22 present).

| Command | Result |
|---|---|
| `make verify` | exit 0. ruff clean; registry schemas current; pytest 248 passed, 3 skipped (no golden cases; two template-only tests); `node --test` 0 tests; validate_schemas ok (14 schemas, 43 data files; warning: `tests/golden/*.yml` matches no files); data dictionary current; claims ok (113 markers, 6 caveats); examples ok (4 commands); no site; social preview ok. It also prints 119 "producer is not used by any marker" warnings. |
| `make ship-check` | exit 0, "ready to ship". |

After the fixes in this audit: `make verify` exit 0 (251 passed, 3 skipped; claims ok with 8 caveats) and `make ship-check` exit 0.

Real data, beyond what `make verify` covers:
- `bc-dataset fetch --source github-mirror --commit ce139aac2d644ecca895e90fc1151f8f1729ae74` worked (one sparse, blobless clone).
- `bc-dataset build` produced exactly the README row counts for all four regions, and `bc-dataset validate --state data/state` passed every gate.
- Every committed file in `samples/` equals the first rows of the fresh build, except `_versions.csv`, which differs only in `retrieved_utc`.
- `bc-dataset save-state` into a copy of `data/state/` changed 0 files.
- Two builds from the same fetch were byte-identical (`diff -r`).
- `bc-dataset crosscheck` against battlecatsinfo at `4baf8c1b` reproduced `registry/checks/battlecatsinfo_crosscheck.yml` exactly.
- The release zip hashes differ from LATEST.json, because the zip includes the retrieval time (see M2).

## 2. Spec acceptance criteria

| # | Criterion | Audit result | Evidence |
|---|---|---|---|
| 1 | `make verify` passes from a fresh clone using fixtures only | Met | Section 1 |
| 2 | Every clean column has a registry entry with sources and a status; the data dictionary is generated from it | Met | `bc-dataset schemas --check`, `tools/data_dictionary.py --check`, registry coverage gate on the real build, tests/test_registry.py |
| 3 | No raw unmapped numeric columns are published | Met | Coverage gate passed on the real build; leak test in tests/test_build_fixtures.py; `not_published` indices in registry/columns.yml are not read by any column |
| 4 | Output is deterministic and hash-verified | Partly met, now fixed for the hash path | Builds from one fetch are byte-identical. Zip bytes depend on `retrieved_utc`, so they differ between fetches of the same commit. The LATEST.json rewrite of published tags (M2) is fixed in b8153f8 |
| 5 | The release workflow runs against fixtures in a dry-run mode and produces the expected assets locally | Partly met | `bc-dataset run --input fixtures/SYNTHETIC_bcdata` and `make fixtures-run` package the fixtures. `.github/workflows/build.yml` itself has no fixtures mode; it always fetches the mirror (m10) |
| 6 | Every README number is produced by `make claims` | Partly met | Counts, versions and agreement figures are claim markers and `make claims` reproduces them. `tools/claims.py --lint-numbers` lists 21 README numbers outside markers (m4) |
| 7 | The final report lists, per column group, confirmed, single-source and unknown counts | Met | docs/STAGE2_REPORT.md, "Columns per group" (unknown columns are given per raw file) |

Also checked against the spec:
- Section 4 scope: `stages` and `stage_spawns` are deferred (D-14). The spec allows fewer tables.
- Section 7: `bcds.py` is 78 lines and checks the hash.
- Section 8, range checks: the gates check only minimum 0 from the schemas, not ranges from observed distributions (m7).
- Section 10, mislabel test: in a scratch clone, swapping the raw indices of `range` and `cost_eoc1_raw` failed `tests/test_build_fixtures.py::test_expected_values`, and on the real build it tripped the changed-share gates (`gate-changed-*`: 2036 of 2063 rows changed). Pointing two columns at one index fails `test_no_raw_index_is_read_twice_in_one_table`.

## 3. Twenty random records, re-derived by hand

Method:
- Seed `20261023` with Python `random.Random(seed).sample(pool, 20)`.
- The pool is every row of the seven clean tables in all four regions of the fresh build: 51,277 rows.
- Each row was re-derived from the raw BCData files at `ce139aac` by a separate scratch script. The script does not import this repo and does not read the registry. Its index meanings are hard-coded from my own reading of BCU `battle/data/DataUnit.java`, `DataEnemy.java` and `pack/PackData.java` at `8920447e`, and its name rule takes the first field of each line.
- Form counts were judged by hand from the row count and unitbuy.csv.

| # | Region | Table | Key | Raw source | Values | Result |
|---|---|---|---|---|---|---|
| 1 | jp | unit_form_stats | unit 345, form 2 | unit346.csv row 3 | 26 | match |
| 2 | jp | unit_form_stats | unit 654, form 2 | unit655.csv row 3 | 26 | match |
| 3 | tw | names | unit 691, form 2 | Unit_Explanation692_tw.csv line 3 | 1 | match |
| 4 | jp | units | unit 525 | unitbuy/unitlevel line 526; 3 rows; buy[23]=15526 so true form; form_count 3 | 23 | match |
| 5 | kr | enemies | enemy 382 | t_unit.csv line 385 | 15 | match |
| 6 | jp | enemy_stats | enemy 749 | t_unit.csv line 752 | 15 | match |
| 7 | jp | unit_form_stats | unit 48, form 0 | unit049.csv row 1 | 26 | match |
| 8 | kr | names | unit 379, form 0 | Unit_Explanation380_ko.csv line 1 | 1 | match |
| 9 | jp | names | unit 119, form 1 | Unit_Explanation120_ja.csv line 2 | 1 | match |
| 10 | en | unit_forms | unit 244, form 1 | unit245.csv (3 rows) | 1 | match |
| 11 | kr | unit_forms | unit 42, form 0 | unit043.csv (3 rows) | 1 | match |
| 12 | en | unit_form_abilities | unit 44, form 1, weaken_immune | unit045.csv row 2, index 51 = 1 | 7 | match |
| 13 | kr | units | unit 378 | 3 rows, no true form fields, third row and name repeat the second; form_count 2 | 23 | match |
| 14 | jp | units | unit 668 | buy[23]=15669; form_count 3 | 23 | match |
| 15 | jp | unit_form_abilities | unit 633, form 2, mini_wave | unit634.csv row 3, index 94 = 1 | 7 | match |
| 16 | jp | enemy_stats | enemy 330 | t_unit.csv line 333 | 15 | match |
| 17 | jp | unit_form_abilities | unit 450, form 1, freeze_immune | unit451.csv row 2 | 7 | match |
| 18 | tw | units | unit 120 | buy[23]=10120; form_count 3 | 23 | match |
| 19 | jp | unit_form_stats | unit 521, form 1 | unit522.csv row 2 | 26 | match |
| 20 | kr | names | unit 488, form 2 | Unit_Explanation489_ko.csv line 3 | 1 | match |

Result: 20 of 20 rows match on every value. These checks show that the build reads the raw files as BCU does. They do not show that BCU's meanings are right in the game; only the wiki and in-game checks in docs/HUMAN_VERIFICATION.md can do that.

## 4. Headline claims, with the analyst choices varied

| README claim | Choice it depends on | Variation tried | Survives? |
|---|---|---|---|
| Row counts, for example `unit_forms` 2,062 (EN) | form_count rule (D-18) | Publish every raw row (up to 4): EN 2,468 (+20%), JP 2,490, KR 2,468, TW 2,468 | **No.** The count is a property of the rule, not of the game. The rule is documented with a caveat (`form-count-rule`) |
| Same | Name-based evidence for form 2: this repo drops a name equal to the previous form's name; nyanko drops it only when the descriptions also match | Apply nyanko's rule | **Partly.** Up to 11 EN, 9 JP, 11 KR and 5 TW units would gain a named third form, for example EN unit 740 (Mimic Cat) and unit 574 (Sagat CC). The rawio docstring and ID_SCHEME say "nyanko's rules" (m2) |
| `units` 830 and `enemies` 750 (EN) | One row per raw file row | Count only rows with a name in the region | **No, if read as "units in the game."** EN has 114 units and 205 enemies without any name (JP 36 and 178, KR 99 and 206, TW 90 and 212). EN unit 788 repeats the Cat's stats. Now stated in docs/ACCURACY.md (`unnamed-rows`) |
| "Stat columns agree with battlecatsinfo on 99.9% to 100.0% of unit forms" (EN) | Compare only the forms listed by the form_count rule | Compare every raw row that battlecatsinfo also has | Yes, roughly: 99.6% to 99.9% per column (the Stage 1 figure). Whole-form agreement on listed forms is 2,057 of 2,059. JP, not quoted in the README, is 98.7% to 99.4% (version gap) |
| Enemies agree 100.0% | Row k after 2 header lines is enemy k | none needed | Yes |
| verified-in-game 0, cross-checked 134, single-source 33, unverified 0 | BCU and nyanko count as independent | Treat nyanko as not independent of BCU, or set it aside under CLAUDE.md section 3 | **No.** 29 items keep a second reading (battlecatsinfo agreement: 13 unit stat columns, 8 enemy stat columns, 3 unit columns, names, 4 unit_id keys); the other 105 become single-source. See M3 |
| "Values are level 1 for cats" | Level multiplier at level 1 | BCU `UnitLevel.getMult(1)` = 1 - lv0/100 + lv0/100 = 1.0 | Yes (before treasures and talents, as the README says) |
| `time_between_attacks_frames` = raw x2 | Scale | BCU `getTBA()` returns tba*2; nyanko declares it Double; battlecatsinfo agrees numerically | Yes |
| Versions EN/KR/TW 14.7.0, JP 15.0.0 | Folder names in latest.txt at ce139aac | Read latest.txt | Yes, for the mirror. The game itself is newer (stale-mirror caveat) |
| Quickstart and SQL outputs | Sample files | `make examples` | Yes |

## 5. Legal and content sweep

| Check | Result |
|---|---|
| Sprites, icons, audio, archives | None tracked. The only image is `.github/social-preview.png` (text and shapes, allowed by ship-check) |
| Raw data dumps | None. `samples/` holds 20-row slices of derived tables; `data/state/` holds row hashes and first-seen versions; fixtures are SYNTHETIC. The largest tracked file is registry/columns.yml (165 KB) |
| In-game descriptions | None in samples or in a full build: the longest name is 31 characters (a KR collab name). Only the first field of each Unit_Explanation line is used |
| Secrets | None. `git grep` for key, token, secret and password patterns finds only test code that builds a fake token at run time and the gh_issue token parameter |
| Personal data and emails | Only noreply and example.invalid addresses in tests |
| Commit authors | All 16 audited commits and the 4 audit commits: `Andrew Morrissey <77601626+ASM-21@users.noreply.github.com>`. ship-check also allows the GitHub Actions bot (template decision 19) |
| Non-affiliation text | Verbatim in README.md, NOTICE, docs/TAKEDOWN.md, PROVENANCE.json and the release README.txt |
| docs/TAKEDOWN.md | Present, plain, names the issue tracker and the GitHub profile |
| NOTICE upstream licences | BCData (both hosts), BCU, nyanko, battlecatsinfo, the wiki and PONOS are listed with licence status. Correct as far as checked: BCU has no LICENSE at 8920447e, `data/LICENSE` in Battle-Cats-Complete is Apache-2.0, battlecatsinfo has MIT |
| Closed fan sites | Not used (mentioned only in CLAUDE.md and RECON) |
| Copied code | None found. The three most complex functions were compared with upstream: `rawio.form_names` against nyanko `cat/unit/unitexplanation.rs::parse_inner` (different structure and a different duplicate rule); `build.form_count` (no upstream equivalent: BCU counts animation folders, nyanko takes every row); `build.ability_rows` against BCU `DataUnit` (registry-driven loop, unlike BCU's per-index branches). The column and trait names follow nyanko's field names (for example `trait_colossus`, `attack_1_damage`); nyanko's data crate is Apache-2.0, so this is allowed |
| Decompilation rule (CLAUDE.md section 3) | **Concern (M3).** nyanko's `data/docs/GRAPHICS.md` says `engine.rs` "was derived from the game", and `data/src/graphics/tools/crash.rs` says "Only the states the decompilation settles are reported." The registry cites nyanko's column tables, whose origin is not stated. Every column also cites BCU, so no fact rests on nyanko alone |

## 6. Statuses in docs/ACCURACY.md against their evidence

- **verified-in-game: 0.** `tests/golden/` holds only README.md. This is consistent: no status claims a golden case.
- **cross-checked: 134.** Each of these items has a BCU and a nyanko citation. RECON section 4c and docs/HOW_COLUMNS_WERE_CONFIRMED.md both say nyanko may have learned from BCU and that this was not checked. README and ACCURACY did not say so (M3).
- **cross-checked with shared or self-referential sources (m6).** The 8 generic `unit_form_abilities` columns list only `registry` as their source. `names.name` is cross-checked by nyanko plus battlecatsinfo names, and both are copies of the same game strings.
- Decisions read after the checks: D-16 defines the two labels, D-23 says "the same build gives the same bytes" (true for one fetch, see M2), and D-27 records the retrieval time. No decision explains the LATEST.json rewrite or the nyanko origin question.

## 7. Docs

- **Commands.** All 4 console examples run (`make examples`). The other shell blocks were run by hand: the MAINTAINING.md "Rerun by hand" sequence (fetch, build, validate, release, save-state; `samples` into a scratch folder) and `make verify` from CONTRIBUTING.md. The README `pip install git+...` block could not work as written (M1, fixed). The new README block, `pip install .` from a clone and then `bc-dataset --help`, was run in a fresh virtual environment.
- **Numbers outside claim markers.** `tools/claims.py --lint-numbers` lists 724 numbers outside markers across README and docs, 21 of them in README. Most of the README ones are decision numbers, exit codes, "30 seconds" and the licence version. Two are data facts: "`unit_id` 0 is the Cat" and "20-row samples" (m4).
- **Scope words.** "accurate", "complete" and "verified" appear only in headings, label definitions and scoped sentences.

## 8. CLI

- `--help` has 6 examples and lists the exit codes.
- Error paths tried: missing input folder, an input folder with no manifest, missing build folder for validate, release and samples, an unknown command, the Forgejo source (exit 3, plain message), a non-integer raw cell, and an existing fetch folder. All give a plain "error / why / what to do" message with the documented exit code and no traceback.
- Gaps: the raw-cell error does not name the file (m5), and `bc-dataset golden` with no cases prints nothing and exits 0 (m9).
- There is no site, so the phone-width, keyboard and network checks do not apply.

## Findings

### Blocker

None.

### Major

**M1. The documented install path did not work. Fixed in 5aced41.**
- Evidence: README said `pip install git+https://github.com/ASM-21/bc-dataset` and then `bc-dataset --help`. After installing, `bc-dataset schemas --check` and `bc-dataset run --input fixtures/SYNTHETIC_bcdata ...` both failed with `error: missing file: .../lib/python3.12/registry/columns.yml` and the wrong advice "run the earlier pipeline step first". The registry path was resolved next to the installed package.
- Reproduce: `uv venv v && VIRTUAL_ENV=v uv pip install . && cd /tmp && <repo>/v/bin/bc-dataset schemas --check`.
- Fix: `registry.find_root()` uses the current folder when it is a clone, and the CLI says plainly that it must run from a clone when no registry is found. README now says to clone, then `pip install .`.
- Tests: `test_find_root_after_pip_install` and `test_missing_registry_says_run_from_a_clone` in tests/test_cli.py.

**M2. LATEST.json could list a hash that the published asset does not have. Fixed in b8153f8.**
- Evidence: the zip includes PROVENANCE.json and `_versions`, which carry `retrieved_utc`. A rebuild of the same mirror commit therefore gives a new hash: for example EN `e4637392...` against LATEST.json `f1e5b808...`. In build.yml the publish step skips a tag that already exists, but `release --published` still wrote the new hash for that tag. bcds.py would then raise HashMismatch on the real asset. This happens on a `force` rerun, and whenever the mirror moves for one region while another region's version stays the same. Publishing is off, so it has not happened. The LATEST.json note also said the hash survives any rebuild.
- Reproduce: fetch and build twice at different times, then run `bc-dataset release` and compare the hashes. Or call `release.latest_json` with a previous entry that is published and has the same tag.
- Fix: `release.latest_json` keeps a previous entry that is published and has the same tag. The note text in LATEST.json is corrected; no hashes changed.
- Test: `test_published_entry_is_not_overwritten_by_a_rebuild` in tests/test_build_fixtures.py.

**M3. `cross-checked` depends on an independence that was never checked, and on a source with decompilation-derived parts. Partly fixed (caveat) in 7fd9624; the decision is open.**
- Evidence: see sections 4, 5 and 6. Without nyanko, 105 of the 134 cross-checked items become single-source.
- Fix so far: README now carries a marked caveat, `xcheck-independence`, and ACCURACY's label definition points to it.
- Open, for Andrew: (a) accept nyanko as a cited source despite its own statement about the game's decompilation, or drop it under CLAUDE.md section 3; (b) relabel the 105 items as `single-source`, or keep the label with the caveat. Changing the labels changes headline numbers, so it was not done in the audit. Either way, BCU stays as a source for every column.

### Minor

- **m1. Unnamed rows are published with no flag. Fixed (docs) in 7fd9624.** Counts are in section 4. ACCURACY now has the marked caveat `unnamed-rows`. A per-row flag would be a feature, so it is not added.
- **m2. Form-count sensitivity, and a "follows nyanko" claim that is not exact. Open.** Section 4 gives the numbers. The rule is Andrew's choice (D-18, D-19). The rawio.py docstring, D-19 and docs/ID_SCHEME.md should say that the duplicate-name rule is stricter than nyanko's.
- **m3. The cross-check range in the README depends on comparing listed forms only. Open, no change needed.** The claim is scoped to EN and stays above 99.5% under the variation.
- **m4. 21 README numbers outside claim markers. Open.** Two are data facts ("`unit_id` 0 is the Cat", "20-row samples"); the rest are not data. Adding producers for them is optional.
- **m5. A raw-format error does not name the file.** For example, `cannot build: cell 0 is not an integer: 'abc'`. Reproduce by editing one cell of a fixture unit file and running `bc-dataset run`. Open: the fix touches the main build loop, and the message still names the problem and the exit code is right.
- **m6. Self-referential or shared-origin `cross-checked` labels.** The 8 generic `unit_form_abilities` columns cite only `registry`; `names.name` agreement compares copies of the same strings. Open, part of the M3 decision.
- **m7. Value-range gates are weak.** Schemas check only minimum 0 (and `form` up to 3). Spec section 8 asks for documented ranges from observed distributions. Open: adding gates is new work.
- **m8. Golden cases cannot reach the current builds.** A case is compared only when its `game_version` matches a build. The builds are 14.7.0 and 15.0.0, while players are on newer versions, so in-game checks recorded today will not be compared until the data source moves. The HUMAN_VERIFICATION.md example uses 15.6.0. Open, for Andrew.
- **m9. `bc-dataset golden` with no cases prints nothing and exits 0.** Open, cosmetic.
- **m10. build.yml has no fixtures dry-run mode (spec criterion 5).** The CLI `run` and `make fixtures-run` cover the same packaging locally. Open.

Also noted, not counted: `make verify` prints 119 "producer is not used by any marker" warnings, which hide real warnings. The Forgejo-disabled error repeats its own "Why" inside the "what" line.

## Fixes made in this audit

| Commit | Finding | Test |
|---|---|---|
| 5aced41 | M1: installed CLI finds the registry in a clone and explains when it is missing; README install steps | tests/test_cli.py: `test_find_root_after_pip_install`, `test_missing_registry_says_run_from_a_clone` |
| b8153f8 | M2: keep a published release's LATEST.json entry; correct the LATEST.json note | tests/test_build_fixtures.py: `test_published_entry_is_not_overwritten_by_a_rebuild` |
| 7fd9624 | M3 (caveat) and m1: caveats `xcheck-independence` and `unnamed-rows` | caveats.txt, enforced by `tools/claims.py` in `make verify` |

No headline number or scope changed, so no claim marker was rewritten.

## Needs a human

1. Andrew: decide M3 (nyanko as a source, and the `cross-checked` labels).
2. Andrew: decide the form-count and duplicate-name rule (m2), and how golden cases should work while the data is older than the game (m8).
3. Players: the wiki sample and in-game checks in docs/HUMAN_VERIFICATION.md. They are still the only way to show that the column meanings are right in the game. This audit only shows that the tables match the raw files as BCU reads them.
4. First Actions run: confirm byte-identical builds on the runner and that a `force` rerun leaves published LATEST.json entries alone (docs/FIRST_RUN_CHECKLIST.md).

## How to reproduce this audit's data checks

Work in a scratch folder outside the repo, then:

1. Run `bc-dataset fetch --source github-mirror --dest <scratch>/fetch --commit ce139aac2d644ecca895e90fc1151f8f1729ae74`.
2. Run `bc-dataset build --input <scratch>/fetch --out <scratch>/out --state data/state`, then `validate`.
3. Compare `<scratch>/out/*/csv/*.csv` with `samples/` and run `save-state` into a copy of `data/state/`.
4. For the 20 rows, draw with `random.Random(20261023).sample(pool, 20)`, where the pool is the rows of the seven clean tables, read region folders in sorted order and tables in this order: units, unit_forms, unit_form_stats, unit_form_abilities, enemies, enemy_stats, names. Then read each raw value by index.
5. For the cross-check, run `bc-dataset crosscheck --out <scratch>/out --battlecatsinfo <battlecatsinfo checkout at 4baf8c1b>/data`.
