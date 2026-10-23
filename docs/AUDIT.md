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
