# Audit 6 (delta 63c1dd8..HEAD)

Audit date: 2026-12-01. Run by a fresh session that did not build these changes. Audited: the three commits 89aefe1, c41606f and 65f79b6 on branch duet/jp16-layout (D-77: jp 16.0.x Map_option.csv with 21 cells, StageName field counts, a new StageName guard). Evidence: the survey of 2026-11-30 (bc-suite-wip run 46514426956, Forgejo 2e46e56, 8 folders) and, for comparison, the survey of 2026-11-11 (run 43016863661, Forgejo 8644713, 55 folders). No raw game file was available; no network was used.

**Verdict: ship (merge the branch), after Andrew's launch-order choice in D-77.** No blocker, major or minor defect in the delta; no fix was needed. One fail-closed gap is open by design (A6-m1), with the reason recorded in D-77.

| Severity | Found | Fixed | Open |
|---|---|---|---|
| Blocker | 0 | 0 | 0 |
| Major | 0 | 0 | 0 |
| Minor | 1 | 0 | 1 (by design, see A6-m1) |
| Note | 3 | 0 | 3 |

### A6-1. Gates

At 65f79b6, `PYTHONPATH=src make verify PY=python3`: exit 0 (ruff clean; 486 passed, 20 skipped, the same skip reasons as audit 5: form-count rows of other versions, the golden test, two template-only tests; claims ok, 353 markers, 12 caveats; examples ok, 4 commands). `PYTHONPATH=src make ship-check PY=python3`: "ready to ship". Every commit in the delta has author and committer `Andrew Morrissey <77601626+ASM-21@users.noreply.github.com>`.

### A6-2. What the delta touches

`git diff --stat 63c1dd8..HEAD`: src/bc_dataset/rawio.py (header tuple entry, StageName guard, docstrings), registry/columns.yml (`'21'` in `raw_index_by_layout` of the five Map_option.csv columns; the not-published reason), schemas/registry.schema.json (description only), tests (one new file, two expected-set updates), docs. Nothing under data/ (data/handover included), samples/, LATEST.json, .github/workflows, `pipeline.match_tables` or the claims changed. Reproduce: `git diff --name-only 63c1dd8..HEAD`.

Fixture build at 63c1dd8 and at HEAD (`python -m bc_dataset run --input fixtures/SYNTHETIC_bcdata`, a git worktree for the old commit): every CSV, Parquet and JSON output is byte-identical apart from retrieval times. The release zips differ only in their copies of registry/columns.yml and DATA_DICTIONARY.md (see A6-n2).

### A6-3. Against the survey

- Map_option.csv: the 2e46e56 survey shows exactly two headers: the 20-cell header (en, kr, tw 15.7.1; jp 15.7.2; 1,298 rows of 20 cells each) and a 21-cell header (jp 16.0.0 to 16.0.3; 1,305 rows of 21 cells each). The 21-cell header added to `rawio.MAP_OPTION_HEADERS` equals the survey's header string. `上限拡張指定` is the only new name, at cell 19, after every cell the dataset reads; `stageID`, `星解放` and `星1倍率` to `星4倍率` keep cells 0, 1 and 3 to 6. The parser reads cells by name, so it reads exactly the cells it read before for every old layout.
- The new cell: not in `MAP_OPTION_NAMES`, no registry column has it as `raw_header`, and it is named in the not-published reason (OQ-35). A test writes a sentinel into it and checks no output contains it.
- No other surveyed layout fact is new: comparing every file of the 8 new folders with the union over the 55 older folders, the only new header is Map_option.csv's 21-cell one, the only new fields-per-row value outside StageName files is Map_option.csv's 21, and the only new quirk is StageName_RPR_ja's line ends (RPR is not read). Stage files gained rows and files only.
- StageName: the test constants (SURVEY_FIELDS, RND 217 stage files in 37 maps and RR 50 in 50 for en 15.7.1, RPR 78 files) match both surveys; kr and tw 15.6.1 had the same 9 and 17 trailing-delimiter rows as en. No StageName file in either survey has more end markers than data rows, so the new guard cannot stop a build of 8644713 or 2e46e56.
- The guard exits with code 2 through the CLI: a SYNTHETIC copy of the fixture with a second `＠` on one StageName line gives `exit=2` and the "2 end markers" message (reproduce: append `,SYNTHETIC x,＠` to line 1 of fixtures' StageName_RS_ja.csv in a copy and run `python -m bc_dataset run`).

### A6-4. Planted defects (each reverted after the run)

| Planted in rawio.py | Caught by |
|---|---|
| 21-cell header with `上限拡張指定` one cell earlier (before `ステージ全表示設定`) | test_the_21_cell_header_is_a_known_layout |
| 21-cell header with the new cell at cell 3, shifting the stars | 7 tests, including test_registry_star_indices_name_the_old_header and test_columns_table_gives_the_cell_of_the_layout_it_read[21] |
| StageName guard removed | test_more_end_markers_than_lines_stops_the_build, test_the_guard_is_the_survey_statistic |
| Guard tightened to `>=` | 6 tests (the guard would stop surveyed shapes) |
| Row-length check in `map_option` removed | test_a_20_cell_row_under_the_21_cell_header_stops_the_build, test_a_shifted_map_option_line_under_the_old_header_fails |
| `上限拡張指定` added to `MAP_OPTION_NAMES` | 6 tests in test_stage_options.py |

The tests also cover another order of the same names and a 22-cell line (test_any_other_new_layout_still_stops_the_build).

### A6-m1 (minor, open by design). The StageName guard counts markers per file, not per line

`rawio.stage_names` refuses a file only when its end markers outnumber its non-blank lines. A file where one line holds two maps and another line has no marker passes, and the second map's names are dropped. Reproduce: a file `SYNTHETIC a,＠,SYNTHETIC b,＠` / `SYNTHETIC c` returns `{(0, 0): 'SYNTHETIC a', (1, 0): 'SYNTHETIC c'}`. StageName_RH has lines without markers (66 markers in 73 lines in jp 16.0.0), so the gap is reachable for a published family. Not fixed: D-77 records it, and a per-line rule cannot be checked against the 8644713 raw files that the D-72 launch run reads again, because the survey counts markers per file only. To close it: add a per-line marker count to `bc-dataset survey`, run it on 8644713 and 2e46e56, and tighten the guard if no line has two markers.

### Notes

- A6-n1. The title of c41606f says "read past trailing empty fields", but the reading did not change (names were already read up to the marker); the commit body and D-77 say so correctly. History not rewritten.
- A6-n2. On this branch a build of 8644713 gives the same tables, but its zips carry the new registry/columns.yml and DATA_DICTIONARY.md. `match-tables` compares only the CSV tables (with `_columns` ignored), and zip hashes already change per run (retrieval time, LATEST.json note), so the D-72 launch check is unaffected. D-77's "byte for byte" is about tables, which holds.
- A6-n3. SYNTHETIC labelling (A5): the new tests write only copies of fixtures/SYNTHETIC_bcdata or SYNTHETIC names and values into tmp folders; nothing new is committed under fixtures/. The module docstring says the files are SYNTHETIC and that only the header row and field counts come from the surveys. No doc presents them as real data. Legal sweep: the delta adds Japanese column names from a header row (as for earlier layouts), counts and field counts; no game values, text beyond names, raw files or upstream code.

### A6-5. Claims in D-77 and PROGRESS checked

Held: the file-by-file changes (RND 9 and RR 17 trailing-delimiter rows to 0 in en, kr and tw; RND +2 rows, RR +1; fields now equal jp's), StageName_RS_en 2,997 fields in 436 lines for 1,217 stage files, 62 surveyed folders (jp 15.7.2 in both), RH 66 markers in 73 lines and RM none, the Enemyname.tsv and StageName_RT line-end changes, `--min-version` 15.7.1 (so en, kr, tw 15.7.0 not surveyed), 19 new test cases, the version gate (validate.py "version") that makes the launch order matter, and "launch path not changed".

### For a human

1. Andrew: the launch order in D-77 (launch from 8644713 before merging, or a new handover from 2e46e56).
2. After merge: read the gate report of the first live build of 2e46e56 (row-count, changed-share, regions gates); not checkable here.
3. OQ-35: a source for `上限拡張指定` (BCU at a 16.0-aware commit or battlecatsinfo data from 16.0).
4. A6-m1: the per-line survey statistic.

# Audit 5: a06b9be..HEAD, before going public

Audit date: 2026-11-26, with one pause for a usage limit. Run by a fresh session that did not build these changes. Audited: the nine commits from `1745408` to `8ea0790` (D-69 to D-76), plus a public-readiness sweep of the whole repo and its history. Every "done" and "passes" was treated as unverified.

**Verdict: push public now** (at the commit that adds this section). No blocker or major finding. The four minor findings and one wording note are fixed in ad4e703, 2bada4d and 2efa6bd. No table, schema or headline number changed.

| Severity | Found | Fixed | Open |
|---|---|---|---|
| Blocker | 0 | 0 | 0 |
| Major | 0 | 0 | 0 |
| Minor | 4 | 4 | 0 |
| Note | 4 | 1 | 3 |

### A5-1. Fresh clone

`git clone` of the local repo into a scratch folder, then `make verify` and `make ship-check`:
- 8ea0790 (as handed over): verify exit 0 (453 passed, 20 skipped: the 17 form-count rows of 14.7.0 and 15.0.0, the golden test, two template-only tests; claims ok, 353 markers, 12 caveats); ship-check "ready to ship".
- 2efa6bd (after the fixes): verify exit 0 (466 passed, 20 skipped); ship-check "ready to ship". Again after this section's commit.
- The README commands work for a stranger: in a new venv, `pip install .`, `bc-dataset --help`, `python -m bc_dataset run --input fixtures/SYNTHETIC_bcdata --work build/demo` and the three examples (after `pip install pandas duckdb`) print what the README shows, and leave the tree clean.

### A5-2. The commits

| Commit | Claim | Checked | Result |
|---|---|---|---|
| 1745408 (D-69) | `_columns` gives the cell of each header-row column in the file the build read, plus `raw_header` | A5-3; code path traced (`pipeline.build_all` is the only caller of `output.write_region`, and `columns_rows` refuses a missing cell); tests for all four layouts and for a moved Stage_option.csv or Charagroup.csv cell | Holds |
| 768dcb4 (D-70) | 10 stale entries pruned; the other 16 occur in the zips; unused entries warn | `validate.check_regions` on the four unpacked zips: with the new list, 0 failures and 0 warnings; with the list at a06b9be, 0 failures and exactly 10 warnings (max_plus_level of 202, 342, 375, 635, 689; en and kr against tw) | Holds |
| 0e2fc27 (D-71) | D-61 settled, removed from "for Andrew" lists | grep of the docs | Holds. Docs only |
| 6f3c426 (D-72, D-74, D-75) | `match-tables`, `require_same_tables`, git check, one schedule a day | below | Holds for the launch run; A5-m1 and A5-m2 |
| 84a6419 (D-73) | BCU's respawn rule; a second such line in every region | EStage.java lines 56 to 59, 63 to 67 and 180, Stage.java 221 and 222, read at 8920447e (git fetch from github.com); the zips' `stage_spawns` have exactly RA-068-01 (600, 300; count 1) and RSR-021-02 (2,200, 2,100; count 0) with the minimum above the maximum, in all four regions | Holds |
| 1ce6fa0, 7ce58a9 | Progress and post-audit rows | Read | Holds |
| 05d39bb (D-76) | Wiki readings folded in | A5-4 | Holds, one sentence too strong (A5-n1) |
| 8ea0790 | Docstring wrap | Read | Holds |

The launch path (FIRST_RUN_CHECKLIST item 15, LAUNCH_CHECKLIST, build.yml):
- **Nothing is published while BC_DATASET_PUBLISH is unset.** `gh release` and `release --published` appear only in the "Publish releases" step, whose condition needs `vars.BC_DATASET_PUBLISH == 'true'`. With the variable unset a run still commits LATEST.json (`published: false`), samples/, data/state/, README.md and docs, as audit 4 recorded.
- **`match-tables` stops on any table difference.** For every region of data/handover, the build must have that region, and every table other than `_columns` must have the same game version, row count and CSV SHA-256; a table only on one side is a difference. It reads PROVENANCE.json and retrieval times not at all. A failure fails the step, and every later step's condition carries the implicit `success()`, so packaging, publishing and the commit are skipped; only "Report failures" (`failure()`) runs. No later step uses `always()` (now tested). What it does not compare is listed in A5-n2.
- **data/handover is a faithful record.** The four zips in the hand-over folder pass their SHA256SUMS. Each zip's csv/_versions.csv is byte-identical to data/handover/<region>/_versions.csv, and each of the 16 rows per region gives the sha256 and row count of that zip's CSV (64 of 64). Every zip CSV is listed except `_versions` itself.
- **The launch build should give the same tables.** No table column holds a schema version, builder version or retrieval time (only `_versions` does). The source changes since 9d8aafd, where the zips were built, touch `_columns`, the CLI, validation warnings and the check-file caveat, not the table rows. `first_seen_version` comes from data/state/*/first_seen.csv, which equals the zips' `units` and `enemies` values for all 6,649 entries. A fresh build of Forgejo 8644713 could not be run here (Forgejo is blocked from this sandbox and no raw copy is kept), so the launch run's own `match-tables` is the check; it fails closed.
- **Forgejo once a day, by git.** One cron (`41 5 * * *`); bc-changes' update.yml runs at `41 17 * * *`. Each run makes one `git ls-remote` and fetches only if Forgejo moved or "force" is set; fetch.py runs git as a subprocess and imports no HTTP client. Runs by hand are not capped (D-74).
- **Permissions and pins.** Top level `contents: read`; the build job `contents: write` and `issues: write`; the dry run and ci.yml read only. All three action SHAs equal their tags by `git ls-remote` today (checkout v7.0.1, setup-python v7.0.0, setup-uv v10.3.0).

### A5-3. The `_columns` star entries, re-derived

The Map_option.csv first lines recorded by the survey (55 folders, Forgejo 8644713) are, for en, kr and tw 15.6.1 and jp 15.7.2, the 20-cell layout (`stageID,星解放,裏星解放,星1倍率,...`). Reading the cell of each name from that line by hand gives star_count 1, star_1 to star_4 cells 3, 4, 5 and 6. A folder made from the SYNTHETIC fixture with each zip version's three recorded header lines, passed through `build.header_cells` and `output.columns_rows`, gives the same five cells and header names in all four regions. The Stage_option.csv and Charagroup.csv cells (`対応★` 1 to `groupID` 8; `group_id` 0, `group_type` 2, `chara_id` 3) equal the registry's raw_index, as the build requires. The survey's four Map_option.csv headers equal `rawio.MAP_OPTION_HEADERS` character for character. The handed-over zips still say cells 2 to 5 for the stars; the launch build replaces them.

### A5-4. D-76 against the capture

The capture of 2026-11-26 supports the jp 740 reading (Cat Release Order rev 514398 row 740; Trash Cat rev 518851, "ENGLISH EXCLUSIVE", may also appear in TW and KR, added in 13.3, unobtainable). For Heracrist (rev 518586) it gives description tabs only: two forms and empty template text in EN, TW and KR, Dark Heracrist in JP, and "True Form added in Version 13.6" with no version named. The repo keeps that apart: the six en, kr and tw rows are `template match`, not `match`; `form_count` stays single-source; the in-game check stays open. One sentence went further (A5-n1, fixed).

### A5-5. Public readiness (whole repo and history)

- Secrets: none (`git grep` for GitHub, AWS and private-key patterns, password and token assignments; the only token is the one test_ship_check.py builds at run time).
- Personal data: only the identity block (name, GitHub, ORCID in CITATION.cff and CLAUDE.md). No phone number, private email address, employer or home location.
- Commit identities: all 76 commits, this one included, are authored and committed as 77601626+ASM-21@users.noreply.github.com. One branch, `main`; no tags, remotes or stashes.
- Raw game files: none tracked and none in history (every path ever committed checked; the largest blob is registry/columns.yml at 337 KB). The SYNTHETIC option files carry the real column-name rows, names only (D-69).
- Internal paths and session links: eleven sandbox paths in this file (A5-m3, fixed); no session link in any file. The session trailer is only in commit messages.
- Non-affiliation text verbatim in README, NOTICE, TAKEDOWN.md and the release README; TAKEDOWN.md says how to reach the maintainer; NOTICE lists every upstream with its licence status.
- fieryhenry's credit is his suggested sentence character for character (his reply, pasted on 2026-11-09) in README, NOTICE, LIVE_DATA and `release.CREDIT`, which writes it into every release README.
- Private-suite references: "the orchestrator" and "bc-suite-wip" were not explained (A5-m4, fixed). data/handover and the "handed-over zips" are explained in D-72 and FIRST_RUN_CHECKLIST item 15.

### Findings

**A5-m1 (minor). The first release could bypass the launch check. Fixed in ad4e703.**
- Evidence: item 15 has Andrew set BC_DATASET_PUBLISH before the launch run. "Publish releases" needed only that variable. A scheduled run at 05:41 UTC in between, after Forgejo moved, or a run by hand without the box ticked, would have published a newer version without `match-tables`, against D-72.
- Fix: a step reads LATEST.json before packaging (which rewrites it); publishing needs `require_same_tables` until one entry is `published: true`, and a warning step says when it was held back. Item 15, LAUNCH_CHECKLIST and D-72 say so.
- Test: tests/test_build_workflow.py (step order, conditions, the LATEST.json read with jq). The old workflow fails it.

**A5-m2 (minor). The git 2.44 check passed when it could not read the version. Fixed in ad4e703.**
- Evidence: `[ "x" -lt 2 ]` inside `if` is an error, not a stop, so a version line without numbers passed (shown by the new test on the old step: "git version x.y" and an empty line exit 0).
- Fix: the step matches `git version N.N` and stops otherwise. Test: `test_git_version_check`, seven cases, with a stand-in git.

**A5-m3 (minor). Sandbox paths in this file. Fixed in 2bada4d.** Audits 2 to 4 named eleven scratch paths of the build machine. They now read `<scratch>/...`. tests/test_public_text.py fails on any tracked file with such a path or a session link.

**A5-m4 (minor). Private names unexplained. Fixed in 2bada4d (PROGRESS in this section's commit).** HUMAN_VERIFICATION ("checks only a person can do") and ACCURACY said steps were done "by the orchestrator" without saying it is the AI session that coordinates the build, and DECISIONS, LIVE_DATA and PROGRESS cite "bc-suite-wip" runs a reader cannot open. Both are now explained where they are used. Docs only.

**A5-n1 (note). D-76 wording. Fixed in 2efa6bd.** D-76 said the page explains the open point because "added in Version 13.6" is the JP True Form; OQ-5 said the page showed that. The page does not say which version that line means; both now say so.

**A5-n2 (note, open). What `match-tables` does not compare.** Only the CSV form of each table is hashed; the JSON and Parquet copies are written from the same rows by writers that did not change since 9d8aafd. A build region that is not in data/handover would not be reported; the build reads only en, jp, kr and tw. `_versions` fields other than game version, rows and hash (source commit, schema and builder version) are not compared, by design.

**A5-n3 (note, open, older than this delta). A failure after "Publish releases".** Publishing comes before "Update samples, state and claims" (which runs `make verify`) and the commit. If a later step fails, the releases exist while LATEST.json says unpublished, and a forced rerun would record the rebuilt zips' hashes. FIRST_RUN_CHECKLIST item 15 now says: delete the new releases and tags, fix the cause, run the item again.

**A5-n4 (note, open).** samples/*/_versions.csv still say schema 1.3.3 while samples/*/_columns.* have the 1.4.0 `raw_header` column (D-69 says so); the launch build makes them agree.

### Open items for Andrew, on the public repo

1. After the push: labels `wrong-value`, `column-meaning`, `pipeline-failure`; description, topics and social preview (LAUNCH_CHECKLIST); if branch protection is on, let `github-actions[bot]` push.
2. Leave BC_DATASET_PUBLISH unset. Run `build` once by hand without "force" (item 10: `changed=false`, no fetch) and check that ci passed.
3. Launch (item 15), after telling fieryhenry: set the variable, then one run with "force" and "require_same_tables".
4. The README names the sibling repos under https://github.com/ASM-21; they are found there only once they are public.
5. Human checks as before: OQ-34 in game (step 19), Heracrist in the EN Cat Guide (OQ-5).

# Audit 4: delta audit of 5b30c99..HEAD (live data)

Audit dates: 2026-11-19 to 2026-11-25, with pauses for usage limits and one container restart. Run by a fresh session that did not build this repo or the increment. Audited: every commit after audit 3's last commit `5b30c99`, up to `f48d1eb`. That covers battlecatsinfo's move to a consistency check (D-53), the wiki sample counted as a second source with the asterisk (D-54 to D-56), the Forgejo fetch by git and `survey` (D-58, D-59), the picture-book form count and its bound (D-60, D-66), the placeholder rule (D-61, D-66), the Map_option.csv header reader (D-63), the wiki results (D-65), the battlecatsinfo item list (D-67), and the move of samples, state, LATEST.json and claims to the live data (D-68). The last two commits (9206346, f48d1eb) redo a commit lost in a workspace reset; they were judged like the rest. Every "done", "verified", "matches" and "passes" claim was treated as unverified. docs/DECISIONS.md and docs/PROGRESS.md were read only after the checks in sections A4-1 to A4-5.

## Summary

**Verdict: ship.** The fixes this audit found are committed (c3e30d6, a745a49, 9bcd654, df5d77a). No blocker or major finding. The four zips handed to the sibling tools (en, kr and tw 15.6.1, jp 15.7.2; Forgejo 8644713) are sound: an independent re-derivation from the live raw files matched every compared value of every compared table, in all four regions. Publishing stays off (D-3).

| Severity | Found | Fixed in this audit | Left open |
|---|---|---|---|
| Blocker | 0 | 0 | 0 |
| Major | 0 | 0 | 0 |
| Minor | 7 | 5 | 2 |

Top risks:
1. **Metadata in the handed-over zips is behind the code (A4-m2, A4-m6).** Their `_columns` table gives the star columns of `stage_maps` the raw_index of the 17-cell Map_option.csv layout (cell 2 for star 1), while in 15.6.1 and 15.7.2 star 1 is cell 3. Their PROVENANCE.json still calls battlecatsinfo a "Value cross-check". The values themselves are right. The PROVENANCE text is fixed for the next build; the raw_index needs a decision and a rebuild.
2. **Doc numbers that the scheduled build would have left stale (A4-m1, fixed).** The README, FAQ and ACCURACY named the source commit and the fetch day as plain text. The build workflow rewrites claim markers and commits the README, so after the next Forgejo move they would have named the old commit.
3. **D-67 said it explained every battlecatsinfo item below 100%, and it missed three stage items (A4-m3, fixed).** One of them is a real raw-data oddity: spawn line RSR-021-02 line 3 has its respawn minimum above its maximum in every region. The value is published as it is; what the game does is UNKNOWN (OQ-34).

What held up:
- The live tables. An independent script, written for this audit from BCU's index meanings (not importing this repo), read the live raw files in Actions (run 44680041847). It compared every row of `units`, `unit_form_stats`, `enemies`, `enemy_stats`, `stages` and `stage_maps`, and every stage's spawn lines and every map's restriction rows by hash, with the four zips: **0 differences**. 24 of 24 seeded records also match (A4-3).
- The new rules. Every unit left out as a placeholder is a copy of the Cat with no name in its region; no unnamed unit with a Cat row is kept. The form-count bound only acts in en 15.1.0 to 15.3.0, and there it gives the count that later versions' own picture book confirms. Map_option.csv's 18-, 19- and 20-cell layouts are read correctly.
- The fetch. Traced on a local repository, it opens exactly two connections to the server (one shallow blobless fetch, one batched blob fetch at checkout) and checks out only the parser's files. git sends the User-Agent that names the repo.

## A4-1. Fresh clone: make verify and make ship-check

Method: `git clone` of the local repo into `<scratch>/delta-bc-dataset/`, then `make verify` and `make ship-check` there.

| Commit | `make verify` | `make ship-check` |
|---|---|---|
| `f48d1eb` (as handed over) | exit 0. ruff clean; schemas current; pytest 432 passed, 20 skipped (17 form-count rows for 14.7.0 and 15.0.0, which the live state does not hold; the golden test; two template-only tests); validate_schemas ok (24 schemas, 76 files); dictionary current; claims ok (346 markers, 12 caveats); examples ok (4 commands); social preview ok; 198 "producer is not used" warnings (A3-m5, still open) | exit 0, "ready to ship" |
| `df5d77a` (after the fixes) | exit 0, 438 passed, 20 skipped; claims ok (353 markers, 12 caveats) | exit 0, "ready to ship" |

Other checks:
- LATEST.json's four `asset_sha256` values equal the sha256 of the four zips in the final run's dist/ (run 43124596021) and their SHA256SUMS.
- `samples/` (CSV and JSON) are the first rows of the zips' tables, file by file: 0 differences.
- `data/state/`: `bc-dataset save-state` run on the zips' tables rewrites fingerprints.csv and first_seen.csv byte for byte in all four regions; summary.json differs only in the two fields the zips do not carry (`stage_option_rules`, `forms_beyond_stat_file`). Row counts in summary.json equal the zips'.
- The final run's repo.patch, applied to 9d8aafd, reproduces 9206346 on all 147 files it touches. No source, registry or schema file that shapes the tables changed between 9d8aafd (where the zips were built) and HEAD.
- A local build at HEAD from the GitHub copy (ce139aac; 14.7.0 en, kr, tw and 15.0.0 jp) matches the same independent script on every compared value (A4-3).

## A4-2. The changes, commit by commit

| Commit | Claim | Checked | Test | Result |
|---|---|---|---|---|
| 674a086 | battlecatsinfo is a consistency check (D-53) | `verification_rule` lists `bcu` and `wiki_sample`; battlecatsinfo is under `consistency_checks`; labels recomputed from the registry | tests/test_registry.py | Holds. PROVENANCE.json and the check files' caveat had not followed (A4-m2) |
| f4ff6ec, 2691081 | Wiki sample recorded; `wiki_sample` counted with the asterisk (D-54 to D-56) | Sheets byte-identical to the orchestrator's captures; all 385 dataset values in the sheets equal the 14.7.0 build and the 15.6.1 zip | tests/test_wiki_sample.py | Holds (A4-4 for the cooldown convention) |
| 1d3b593 | `fetch --source forgejo` by git; `survey` | Traced on a local file:// repository: 2 upload-pack connections, only parser files checked out; `GIT_TRACE_CURL` against github.com shows the User-Agent; no web paths in the module; 403 and 429 stop with exit code 4 | tests/test_fetch_forgejo.py, tests/test_survey.py | Holds. `GIT_NO_LAZY_FETCH` needs git 2.44 or later; the sandbox's git is 2.43, GitHub's runners are newer, and build.yml does not print the version (note) |
| 62d9142, 9d8aafd | Form count from nyankoPictureBookData.csv, bounded by the stat file's rows (D-60, D-66) | Re-derived for every unit of 6 live folders and 4 GitHub-copy folders; removing the bound fails a test | tests/test_build_fixtures.py, tests/test_form_counts.py | Holds (A4-3) |
| cc246fe, 9d8aafd | Placeholder units left out, by listed forms (D-61, D-66) | Every unit left out in each live region checked against the raw files; removing the rule, or comparing all rows instead of listed forms, fails a test | tests/test_build_fixtures.py | Holds (A4-3) |
| 0e28022 | Map_option.csv read by its header row (D-63, D-64) | The survey of 55 folders shows exactly the four headers in `MAP_OPTION_HEADERS`, at the versions the comment gives; in the 18-, 19- and 20-cell files every row's stars by header name equal BCU's fixed index (cell 3 on) | tests/test_stage_options.py (unknown header and misfit row stop the build; every layout reads the same stars) | Holds. The registry keeps the 17-cell raw_index on purpose, and the zips' `_columns` shows it (A4-m6) |
| 7be7040 | BCData credit and licence evidence (D-57) | Credit wording, README, NOTICE and the four zips' README.txt; fieryhenry's reply | n/a | Holds (A4-6) |
| 1fb7962 | Wiki results folded in (D-65) | Revision ids in registry/checks/ against the orchestrator's captures | tests/test_wiki_checks.py | Holds |
| 9d8aafd | Live comparison explained item by item (D-67); RND link | Every item below 100% checked against the zips and battlecatsinfo's data | n/a | Three stage items missing (A4-m3) |
| 9206346 | Repo moves to the live data; scheduled build reads Forgejo (D-68) | A4-1; build.yml | tests/test_fetch_forgejo.py (`upstream`) | Holds. Doc numbers outside markers (A4-m1); stale docs (A4-m4, A4-m5) |

The workflows:
- build.yml: third-party actions pinned to full SHAs, each equal to its tag by `git ls-remote` (checkout v7.0.1, setup-python v7.0.0, setup-uv v10.3.0). Top-level permissions `contents: read`; the build job adds only `contents: write` and `issues: write`. User inputs reach the shell through `env`, not inline expressions, and the fetch accepts only HEAD or a full 40-character commit id. No secret beyond `github.token` is used, and none is printed.
- The schedule runs twice a day (05:41 and 17:41 UTC). Each run makes one `git ls-remote` and fetches only if Forgejo moved. Runs started by hand are not capped; that is a person's choice (note).
- Publishing runs only when `vars.BC_DATASET_PUBLISH == 'true'`. While it is unset, a run commits LATEST.json (with `published: false`), samples/, data/state/ and docs, and creates no release.
- ci.yml and keepalive.yml did not change in the delta.

## A4-3. Re-derived records

Method:
- Independent script `<scratch>/delta-bc-dataset/rederive/rederive_live.py` (sha256 d7a07aa92ce940023d6cdb9eeb07c4a5fc0b916014a9777ec7a783dc6d32bb16). Python standard library only; it does not import bc_dataset.
  - Index meanings: BCU at 8920447e (DataUnit.java lines 26 to 160, DataEnemy.java lines 29 to 200, Stage.java lines 143 to 253, Limit.java, MapColc.java lines 103 to 118).
  - Map_option.csv: the file's own header row, cross-checked with BCU's fixed index.
  - Family links: taken as given from registry/stage_families.yml (single-source, D-44).
- It ran in Actions on the live raw files (run 44680041847, BCData 8644713, 47,991 raw files): full output for en, kr and tw 15.6.1 and jp 15.7.2, and units plus Map_option only for en 15.1.0 and en 15.3.0.
- Locally it ran on the GitHub copy (ce139aac) for comparison with a HEAD build. `<scratch>/delta-bc-dataset/scripts/compare.py` compares the output with the tables.
- Seeded sample: `random.Random(20261119)`, script `<scratch>/delta-bc-dataset/scripts/sample_live.py`. For each draw it picks a region with `rng.choice` over the sorted codes, then a row with `rng.randrange` over that region's zip table. Then two units added after 14.7.0 per region for en, kr and jp (`rng.sample`).

Whole tables, live (zips against the live raw files):

| Region | units | unit_form_stats | enemies + enemy_stats | stages | stage_spawns (hash per stage) | stage_maps | stage_restrictions (hash per map) | Differences |
|---|---|---|---|---|---|---|---|---|
| en 15.6.1 | 874 | 2,155 | 788 + 788 | 5,473 | 54,013 lines | 1,135 | 1,417 rows | 0 |
| kr 15.6.1 | 875 | 2,157 | 788 + 788 | 5,473 | 54,013 lines | 1,135 | 1,417 rows | 0 |
| tw 15.6.1 | 874 | 2,154 | 788 + 788 | 5,473 | 54,013 lines | 1,135 | 1,417 rows | 0 |
| jp 15.7.2 | 870 | 2,153 | 792 + 792 | 5,506 | 54,256 lines | 1,143 | 1,417 rows | 0 |

The same comparison on the GitHub copy against a HEAD build (en, kr and tw 14.7.0, jp 15.0.0) also gives 0 differences in every table. The units columns compared are form_count, rarity_code, the two max levels and the 20 growth values (by hash); unit_form_stats compares 26 columns; enemies compares 15 traits and star_code; enemy_stats compares 15 columns.

Seeded records (seed 20261119), all from the live zips:

| # | Region | Table | Key | Values | Result |
|---|---|---|---|---|---|
| 1 | tw | units | 723 | rarity 4, max level 60 plus 70, form_count 3 (picture book 3, 3 rows) | match |
| 2 | jp | units | 877 | rarity 4, 60 plus 70, form_count 2 (picture book 2, 3 rows) | match |
| 3 | en | unit_form_stats | 385/0 | hp 660, attack 120, range 180, all 26 values | match |
| 4 | tw | unit_form_stats | 566/1 | hp 700, attack 480, range 325, cooldown 104, all 26 | match |
| 5 | en | unit_form_stats | 418/0 | hp 1000, attack 150, range 210, all 26 | match |
| 6 | en | enemies | 694 | star_code 1, alien and sage | match |
| 7 | jp | enemies | 741 | star_code 0, traitless | match |
| 8 | kr | enemy_stats | 28 | hp 100, attack 1000, range 110, all 15 | match |
| 9 | tw | enemy_stats | 519 | hp 160000, attack 2500, range 550, all 15 | match |
| 10 | kr | stages | RCA-003-09 | width 5000, base 700000, max 12 | match |
| 11 | jp | stages | RA-007-05 | width 5800, base 500000, max 20 | match |
| 12 | en | stage_spawns | RC-050-02 line 4 | enemy 118, count 8, all 15 columns | match |
| 13 | jp | stage_spawns | RNA-037-05 line 7 | enemy 5, all 15 columns | match |
| 14 | en | stage_spawns | RA-066-07 line 1 | enemy 14, magnification 600, all 15 columns | match |
| 15 | kr | stage_maps | RS 122 (map 1122, 20-cell file) | 1 star level, 100 | match |
| 16 | en | stage_maps | RA 32 (map 24032, 20-cell file) | 1 star level, 100 | match |
| 17 | jp | stage_restrictions | RNA-046-01 rule 0 (map 13046) | star level 4, rarity mask 6; the map's 6 rows by hash | match |
| 18 | kr | stage_restrictions | RC-194-00 rule 0 (map 2194) | star level 4, rarity mask 6; the map's 2 rows by hash | match |
| 19 | en | new unit | 843 | 2 forms, hp 4000 and 4800, picture book 2 | match |
| 20 | en | new unit | 866 | 2 forms, picture book 2 | match |
| 21 | kr | new unit | 846 | 2 forms, hp 5500 and 6300 | match |
| 22 | kr | new unit | 835 | 2 forms, hp 450 and 550 | match |
| 23 | jp | new unit | 864 | 2 forms, hp 3200 and 4000 | match |
| 24 | jp | new unit | 865 | 2 forms, hp 1360 and 1700 | match |

24 of 24 match.

Named cases (live raw files against the zips):

| Unit | en | kr | tw | jp | What the raw files show |
|---|---|---|---|---|---|
| 155 | left out | left out | left out | left out | 3 rows equal to the Cat's, no name (jp has only "156-1"-style names); the wiki calls it removed (D-61) |
| 471 Heracrist | 2 | 2 | 2 | 3 | picture book 2 in en, kr and tw 15.6.1, 3 in jp; still open (OQ-5) |
| 714 Kanna | 2 | 2 | 2 | 2 | picture book 2 everywhere, though the files hold 3 names |
| 740 | 2 | 2 (no name) | 2 | left out | jp: all 3 rows copy the Cat's first form, names are "741-1, 仮1" placeholders, picture book 2; elsewhere real stats |
| 788 Stealth Cat | left out | 2 | left out | left out | Cat copies with only "789-2"-style names outside kr |
| new units after 14.7.0 | 46 published | | | 45 published | see records 19 to 24 |

Placeholder rule, every unit left out:
- en and tw: 155 and 788.
- kr: 155.
- jp: 155, 497 to 500, 740 to 745 and 788.
- Each has no name in its region and each listed form equals the Cat's. No kept unit without a name has a row equal to the Cat's on the stat cells. jp 497 to 500 and 741 to 745 are EN-exclusive units (the wiki readings in D-61). jp 740 has no wiki reading yet, but its raw rows are three copies of the Cat's first form (see "Needs a browser or a human").

Form-count bound (D-66):
- en 15.1.0: units 838 and 839 have picture book 2 and a 1-row stat file; en 15.3.0 adds unit 860.
- All three are unnamed one-row units.
- In en 15.6.1 their picture book says 1. So the bound gives the count the files themselves settle on later.
- No unit in the four newest folders is bounded.

Star multipliers in the older layouts:
- en 15.1.0 (18 cells) and en 15.3.0 (19 cells): for all 1,232 and 1,267 rows, the stars read by header name equal BCU's cell-3 reading, and no star 1 is below 100 (a misread of `裏星解放` would give 0 or 1).
- 1,218 and 1,257 of those rows equal the same map's 15.6.1 row. Every other row is a map that later gained star levels or changed them (for example RND maps 3 and 4, 1 star level then 2).

## A4-4. Headline claims, with the analyst choices varied

| Claim | Choices it depends on | Varied how | Survives? |
|---|---|---|---|
| Row counts per table and region (README) | The fetch, file patterns, form and placeholder rules | Recounted from the live raw files by the independent script | Yes |
| Scope: EN, KR, TW 15.6.1 and JP 15.7.2 from Forgejo 8644713 | Which commit and folders | fetch_manifest.json, LATEST.json, PROVENANCE.json, the run's raw-file record | Yes. The commit and date were plain text (A4-m1, fixed) |
| Labels: cross-checked 0, cross-checked\* 20, single-source 262 | Andrew's rule (D-41, note 7), whether the wiki sample counts | Recomputed from the registry: every cross-checked entry carries `independence_unproven: true`; none is `confirmed`. If the wiki is treated like battlecatsinfo (not counted), all 20 become single-source (282). If the cooldown must match without D-56's "wiki shows one frame less" convention, `time_between_attacks_frames` drops out (19 and 263) | Yes, as labelled: the asterisk states exactly this, and D-56 records the convention |
| The wiki sample was compared with EN 14.7.0 and not repeated on 15.6.1 | Version of the comparison | All 385 dataset values in the sheets are unchanged in the 15.6.1 zip | Yes. README, ACCURACY and D-68 say it is a 14.7.0 comparison; nothing presents it as a 15.6.1 check |
| battlecatsinfo consistency 100.0% on EN unit forms and enemies; JP stage pairing 5,501 and 5,473 | Rounding; battlecatsinfo's JP 15.7.1 and TW 15.5 basis | Every item below 100% checked against the zips and battlecatsinfo's own data (below) | Yes. D-67 missed three stage items (A4-m3, fixed) |
| 10 families linked, RND new (D-67) | The D-44 rule | RND: the 2 of 35 maps that disagree are RND 13 and 14, 1 star level in en, kr and tw against 2 in jp and battlecatsinfo, confirmed in the raw files | Yes under the recorded rule; single-source, as labelled |
| Form counts (wiki_form_counts.csv: 41 match, Heracrist open) | Picture book cell 2 (BCSFE's reading), the bound | Bound removed: en 15.1.0 to 15.3.0 stop the build, newest versions unchanged; names as evidence: Kanna and Baozi Cat over-count (D-60) | Yes |
| Placeholders left out | Listed forms vs all rows; names | All rows instead of listed forms: jp 740 (a Cat copy with placeholder names) would be published | Yes; D-66's refinement is needed |
| fieryhenry's permission and credit | His reply | A4-6 | Yes |

The battlecatsinfo items below 100%, checked here against D-67's reasons:
- **form_count, en and kr** (401, 471, 472, 479, 567, 746, 754): the jp 15.7.2 zip has battlecatsinfo's count for each. That is the JP basis.
- **form_count, tw 77**: TW's own picture book gives 2 forms. It is listed in registry/regional_differences.yml.
- **max_plus_level, en and kr** (82, 213, 474 to 477, 557, 831): the jp zip has battlecatsinfo's value for each.
  - For 82, battlecatsinfo's JP value is 0 and its TW value is 10.
  - For tw 213, battlecatsinfo has no TW value, so the comparison meets its JP 40.
- **Names, jp 213 and tw 139 and 213**: battlecatsinfo's catstat.tsv row for 213 holds the Japanese name in its TW column and the English name in its JP column. The raw files hold the region's own names.
- **Names, jp 841, 846 and 849**: the raw names carry one variation selector each, which this dataset strips (D-19) and battlecatsinfo keeps.
- **stage_width, RA-078-05 to -12**: en 4900 against jp 4500, which equals battlecatsinfo.
- **jp RC-101, RC-105 and RC-214**: en 15.6.1 equals battlecatsinfo and the 14.7.0 raw files; jp 15.7.2 changed them.
- **Not in D-67** (added in df5d77a):
  - RS-267-02 line 0 `boss_code`: 0 in en, kr and tw, 1 in jp and battlecatsinfo.
  - RSR-021-02 line 3 respawn: minimum 2,200 above maximum 2,100 in every region's raw cells; battlecatsinfo shows them the other way round.
  - RND maps 13 and 14 star levels: as above.

## A4-5. Legal and content sweep of the diff

- **Raw data.** No raw file is tracked.
  - The new files in the delta are tests, a schema, survey.py, LIVE_DATA.md, wiki check sheets (values and revision links) and SYNTHETIC fixtures.
  - The largest data files are data/state/*/fingerprints.csv (about 118 KB each, short hashes) and registry/columns.yml (334 KB, allowed by exact path, D-52).
- **Secrets and personal data.** None. I ran `git grep` for token, key and password patterns, the maintainer's contact details and employer.
  - The ORCID appears in CITATION.cff and CLAUDE.md, as the identity block intends.
  - The docs name the private workspace repo (bc-suite-wip) and run ids. That is not personal data.
- **Commit addresses.** All 58 commits at f48d1eb, and this audit's commits, use `Andrew Morrissey <77601626+ASM-21@users.noreply.github.com>` as author and committer.
- **Non-affiliation text.** Verbatim in README.md, NOTICE, docs/TAKEDOWN.md, the release notes in build.yml and each of the four zips' README.txt. docs/TAKEDOWN.md is plain and unchanged.
- **Credit.** fieryhenry's wording, character for character ("game data sourced from [BCData](https://git.battlecatsmodding.org/fieryhenry/BCData) which is hosted by [fieryhenry](https://codeberg.org/fieryhenry)"), is in README.md, NOTICE and each zip's README.txt. Each zip's PROVENANCE.json has a shorter credits field, whose battlecatsinfo wording was stale (A4-m2).
- **Permission.** captures/2026-11-09-fieryhenry-reply.md matches D-57's quotes. The repo says he agreed to automated fetches and to derived tables published with credit, and sets no licence or terms of his own, while the game data is PONOS's. That is what he wrote, no more. The message he answered promised a sparse, blobless git fetch at most twice a day with a User-Agent naming the repo, which is what the workflow does.
- **NOTICE.** Adds the credit, BCSFE-Python (GPL-3.0, read only for one file layout, not counted) and the wiki (CC BY-SA 4.0, values and revision links only).

## A4-6. Statuses against their evidence, and the decisions D-53 to D-68

Read after A4-1 to A4-5.
- Every post-audit commit has a decision with its basis: D-53 to D-68 cover all eleven change commits (PROGRESS's table maps each).
- verified-in-game 0: tests/golden/ holds only its README. Consistent.
- cross-checked\* 20: each cites `bcu` and `wiki_sample`, the sheet passes its rule (D-55 confirmed by Andrew), and the loader recomputes the label. Consistent.
- D-60's BCSFE basis: read only for a file layout, labelled single-source, and not counted, because its knowledge of the file is not shown to be free of decompilation. Consistent with CLAUDE.md section 3.
- D-61: Andrew chose the default on 2026-11-19 (orchestrator's note), so its "for Andrew" mark is not counted here. The orchestrator updates the record. The rule itself holds (A4-3).
- D-66: the 10 folders that failed in run 43120101880 all build in run 43124610164 at 9d8aafd. "No unit in any newest build is affected" holds.
- D-67: correct where it gives a reason; incomplete (A4-m3).
- D-68: holds (A4-1).
- The open "for Andrew" items in DECISIONS (D-2, D-3, D-4, D-6, D-9, D-10, D-55) each name their default; D-2, D-3 and D-55 are recorded as settled or confirmed in later entries.

## A4-7. Docs

- **Commands.** `make examples` runs the README's 4 console examples. docs/LIVE_DATA.md is titled and introduced as the commands a GitHub Actions runner uses; they need the runner (this sandbox cannot reach the Forgejo) and are not run by `make examples`. docs/MAINTAINING.md says the same for its "Rerun by hand" block.
- **Numbers in markers.** `tools/claims.py --lint-numbers` found the source commit and the fetch day outside markers in README lines 9 and 158; both are in markers now (A4-m1). The other loose README numbers are the ones audits 1 to 3 accepted (exit codes, "30 seconds", sample sizes, decision ids, licence versions).
- **Scope words.** "accurate", "complete" and "verified" appear only in headings, label names, quotes and scoped sentences.
- **Stale after the move to live data.** I searched for 14.7.0, 15.0.0 and ce139aac.
  - Fixed: README exit codes, the RPR family missing from the stage scope and the completeness line, LIVE_DATA job 2, FIRST_RUN_CHECKLIST items 11 and 17, LAUNCH_CHECKLIST, the check files' caveat and crosscheck.py's docstring.
  - Kept as correct history or format examples: STAGE2_REPORT, HOW_COLUMNS ("then and now"), CLI and schema examples, NOTICE's pin of the GitHub copy.
  - Left: registry/regional_differences.yml's note (A4-m7) and OQ-17's wording, which name 14.7.0 but still describe current differences.
- **LAUNCH_CHECKLIST** now matches the real state (A4-m5).

## A4 findings

### Blocker

None.

### Major

None.

### Minor

**A4-m1. The source commit and fetch day were plain text in docs the scheduled build rewrites. Fixed in c3e30d6.**
- Evidence: README line 9 ("at commit 8644713 (fetched on 2026-11-12)"), README line 158, FAQ "Which game version", ACCURACY "Other limits" (also "20 columns").
- Impact: build.yml runs `tools/claims.py --write` and commits README.md and docs/ after a new build. These values would have kept naming 8644713 while the tables moved on.
- Reproduce: `uv run python tools/claims.py --lint-numbers` at f48d1eb.
- Fix: producers `source-commit` (LATEST.json; fails if regions disagree) and `retrieved-date` (samples/*/_versions.csv); markers in all four places.
- Test: tests/test_claims_source.py (fails on f48d1eb: the commit appears outside a marker).

**A4-m2. Release metadata and the check files still described battlecatsinfo as a cross-check, and the GitHub copy as current. Fixed in a745a49.**
- Evidence: src/bc_dataset/output.py wrote `"credits": "... Value cross-check: battlecatsinfo."` into every PROVENANCE.json, the four handed-over zips included. Both registry/checks/battlecatsinfo_*crosscheck.yml carried "battlecatsinfo is built from newer game versions than the BCData GitHub copy", which is false for jp 15.7.2 against battlecatsinfo's JP 15.7.1.
- Fix: credits say "Consistency check (not a second source)". The caveat is `crosscheck.CAVEAT`, used by the command, and the two committed files' caveat line was replaced by it (nothing else in them changed). The crosscheck.py docstring was updated.
- Test: tests/test_registry.py::test_check_files_and_provenance_call_battlecatsinfo_a_consistency_check (fails on the old code).
- The four zips keep the old PROVENANCE text until the next build. Their tables are not affected.

**A4-m3. D-67 said it listed every item below 100%, and three stage items were missing. Fixed in df5d77a.**
- Evidence: registry/checks/battlecatsinfo_stage_crosscheck.yml has these items, rounded to 100.0% or 99.8% in the claims:
  - RS-267-02 line 0 `boss_code` (en, kr, tw);
  - RSR-021-02 line 3 respawn minimum and maximum (all regions);
  - RND maps 13 and 14 star levels (en, kr, tw).
- PROGRESS repeated "every non-100% item ... is explained".
- Each was confirmed from the live raw files (A4-4).
- Fix: an addendum to D-67; OQ-34 for the spawn line whose minimum exceeds its maximum (published as in the raw cells, no gate compares them); PROGRESS corrected. Docs only.

**A4-m4. README exit codes and stage scope out of date. Fixed in 9bcd654.**
- Exit codes: the README listed exit codes 0 to 3, but the scheduled build can now end with 4 (HTTP 403 or 429).
- Stage scope: the README said stages "cover the map-based stage families only, not the main chapters", and ACCURACY's completeness line named only main chapters and DM as left out. The RPR family, new in 15.6.0 (3 files in each live folder, OQ-32), is also left out.
- Docs only.

**A4-m5. Checklists and LIVE_DATA behind the real state. Fixed in 9bcd654.**
- FIRST_RUN_CHECKLIST:
  - Item 11 asked for two forced runs with no commit. That cannot hold, because every fetch writes a new retrieval time into the zips and samples. It also contradicted item 10, which says not to force while LATEST.json holds the handed-over hashes.
  - Item 17 described the Map_option check from before D-63.
- LAUNCH_CHECKLIST:
  - It still asked to contact fieryhenry and battlecatsinfo, who have both answered.
  - It said wiki steps 1 and 2 make columns `confirmed`; they give `cross-checked*`.
  - Its description dropped "stages" from the spec's text.
- LIVE_DATA job 2 said the committed state was 14.7.0 and 15.0.0.
- Docs only. The draft announcement stays under 120 words (119).

**A4-m6. The zips' `_columns` gives the 17-cell raw_index for the `stage_maps` star columns. Open.**
- Evidence: registry/columns.yml keeps raw_index 2 to 5 for star 1 to 4 on purpose (D-63; test `test_registry_star_indices_name_the_old_header`), and explains in `notes` that the build reads by header name. The `_columns` table carries raw_index but not notes, so the 15.6.1 and 15.7.2 zips say star 1 is cell 2, where it is cell 3 (`裏星解放` is cell 2).
- Who is affected:
  - Anyone tracing a value back to the raw file.
  - bc-changes, which vendors raw_index per column (src/bc_changes/vendor.py) but labels only `confirmed` columns, of which there are none. So nothing is mislabelled today.
- Left open: any change alters `_columns` in the zips, which needs a rebuild in Actions, and the representation is a design choice (for example raw_index null with the header name, or the index of the build's own layout). Recorded for Andrew below.

**A4-m7. registry/regional_differences.yml allows 10 differences that the live data no longer has. Open.**
- Evidence: of its 26 entries, the 10 `max_plus_level` entries for units 202, 342, 375, 635 and 689 (en against tw, kr against tw) do not occur in the live zips; the other 16 do. Its note says each was observed in ce139aac (14.7.0).
- Impact: the regions gate would let those differences come back without notice.
- Left open: pruning the file changes a gate's configuration, which the build owner should do together with its note and a rebuild check. Tightening it would not change the current zips.

Notes, not counted:
- Runs started by hand are not capped at two a day.
- build.yml does not print `git --version`, and `GIT_NO_LAZY_FETCH` needs git 2.44 or later (LIVE_DATA's setup prints it).
- The 198 unused-producer warnings (A3-m5) remain.
- A3-m3 (range gates) and A3-m4 (thin RB and EX links) are still open as audit 3 left them.

## A4 fixes

| Finding | Commit | Test |
|---|---|---|
| A4-m1 commit and fetch day in claim markers | c3e30d6 | tests/test_claims_source.py |
| A4-m2 PROVENANCE credits and check-file caveat | a745a49 | tests/test_registry.py::test_check_files_and_provenance_call_battlecatsinfo_a_consistency_check |
| A4-m4, A4-m5 README, ACCURACY, checklists, LIVE_DATA | 9bcd654 | claims and examples checks in `make verify` |
| A4-m3 D-67 addendum, OQ-34, PROGRESS | df5d77a | n/a (docs) |

No fix changes a table, a schema or a headline number, so nothing needs a rebuild. After the fixes, `make verify` (438 passed, 20 skipped) and `make ship-check` pass from a fresh clone of df5d77a, and again after this report's commit.

## Needs a browser or a human

1. **jp unit 740 (EN "Trash Cat").** It is left out of jp as a placeholder. Its raw rows are three copies of the Cat's first form and its jp names are "741-1, 仮1". D-61's wiki reading covered 741 to 745 but not 740. On the Miraheze wiki, open the Trash Cat page, take the revision link from "View history", and check that it is not in the Japanese version. **Closed on 2026-11-26 (D-76):** the Trash Cat page ([revision 518851](https://battlecats.miraheze.org/w/index.php?title=Trash_Cat_(Special_Cat)&oldid=518851)) marks it English-exclusive (possibly also TW and KR) and unobtainable.
2. **OQ-34.** RSR-021-02 line 3 respawns between 2,200 and 2,100 frames as the files give it. Someone who can play that stage, or read BCU's spawn timer for this case, could say which order the game uses.
3. **Heracrist (471), OQ-5.** Still 2 forms in en, kr and tw 15.6.1 and 3 in jp 15.7.2. Check the EN game or wiki for its True Form. **Wiki part done on 2026-11-26 (D-76):** the page's description tabs ([revision 518586](https://battlecats.miraheze.org/w/index.php?title=Heracrist_(Uber_Rare_Cat)&oldid=518586)) show the True Form for JP only; a template, not a statement, so the in-game check remains.
4. **Andrew, A4-m6:** how `_columns` should give the star columns' cell from 15.1 on (raw_index null plus the header name, or the build's own index), to apply at the next build.
5. **Andrew, A4-m7:** whether to prune the 10 stale entries from registry/regional_differences.yml.
6. **Andrew, the handed-over zips:** their PROVENANCE.json still says "Value cross-check: battlecatsinfo" (A4-m2). If these exact zips become the releases (FIRST_RUN_CHECKLIST item 15), that text ships with them. The next build writes the corrected text.

## How to reproduce this audit's data checks

All in `<scratch>/delta-bc-dataset/` (scratch, not committed):
- Upstream copies:
  - `up/bcdata`: BCData GitHub copy at ce139aac, sparse.
  - `up/bcu`: BCU at 8920447e.
  - `up/bci`: battlecatsinfo at 4baf8c1b, data/ only.
- Zips and comparisons:
  - `zips/`: the four zips of run 43124596021, unpacked.
  - `scripts/cmp_samples.py`: samples and state against the zips.
  - `ssbuild/` and `ssstate/`: state rewritten from the zips.
  - `patchcheck/`: repo.patch applied to 9d8aafd.
- Re-derivation:
  - `rederive/rederive_live.py`: the independent script.
  - `testinput/` and `testout/`: the script on the GitHub copy; `build147/`: the HEAD build to compare with.
  - The live output is `<scratch>/audit-rederive/runs/2026-11-20-bcds-audit4-44680041847/`.
  - `scripts/compare.py <derived folder> <zip csv folder> <out.json>` compares them; results in `cmp147/` and `cmplive/`.
  - `scripts/sample_live.py` (seed 20261119) wrote `sample_live.json`.
- `fetchtest/`: the traced Forgejo-layout fetch.

## Post-audit changes (2026-11-25)

Made after this audit, on Andrew's decisions of 2026-11-25 and two items from the orchestrator. Not audited. No table changed; the next build (the launch build) writes the new metadata.

| Commit | Change |
|---|---|
| 1745408 | A4-m6, D-69: `_columns` gains `raw_header`, and raw_index is the cell in the file each build read (table schema 1.4.0; registry schema 1.4.0 with `raw_header` and, for Map_option.csv, `raw_index_by_layout`). A Stage_option.csv or Charagroup.csv header whose named cell moved stops the build. SYNTHETIC option-file headers are the real column-name rows; samples/*/_columns.* rewritten (only the empty new column and schema_version change). Not audited |
| 768dcb4 | A4-m7, D-70: the 10 stale `max_plus_level` entries removed from registry/regional_differences.yml (the 16 left occur in the four zips, and the gate passes on them); `bc-dataset validate` warns about a listed difference that does not occur. Not audited |
| 0e2fc27 | D-71: Andrew kept D-61's default on 2026-11-19; D-61 leaves every "for Andrew" list. Docs only. Not audited |
| 6f3c426 | D-72: releases from a fresh build at launch; `bc-dataset match-tables` and the build input `require_same_tables` stop the launch run unless every table equals the handed-over zips' (data/handover). D-74: build.yml checks for git 2.44 or later. D-75: build.yml runs once a day at 05:41 UTC, so the suite's scheduled Forgejo reads total two a day with bc-changes at 17:41. Not audited |
| 84a6419 | D-73, OQ-34: BCU at 8920447e waits for the first respawn cell when it is not below the second (EStage.java lines 56 to 59); a second such line (RA-068-01 line 3, spawn count 1) found; HUMAN_VERIFICATION step 19. Notes only. Not audited |
| 05d39bb | D-76: wiki readings of 2026-11-26. jp unit 740 (Trash Cat) is English-exclusive, so this audit's "Needs a browser or a human" item 1 is closed; Heracrist's en, kr and tw rows in wiki_form_counts.csv become `template match` (the description tabs show the True Form for JP only), item 3's wiki part done. Not audited |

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

Method: `git clone` of the local repo into `<scratch>/audit3-bc-dataset/`, then `make verify` and `make ship-check` there.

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
- Seed `20261102`, Python `random.Random(seed)`, script `<scratch>/audit3-bc-dataset/scripts/sample.py`. Plan: 4 `stage_restrictions`, 3 `stage_maps`, 1 `unit_groups`, 1 `unit_group_members`, 3 `enemy_abilities`, 1 `enemies` row with a non-zero `star_code`, 1 `enemies` row drawn from all, then one row each of `unit_form_stats`, `unit_form_abilities`, `enemy_stats`, `stages`, `stage_spawns` and `names`: 14 of 20 from the new tables or `star_code`. Each draw picks a region with `rng.choice` over the sorted codes, then a row with `rng.randrange` over that region's CSV in my build from `ce139aac`.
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

Whole-table check: `<scratch>/audit3-bc-dataset/scripts/rules.py` counts, from the raw files alone, one row per Stage_option.csv rule of the nine linked collections and per stage file it applies to: 1,410 in each region, equal to the published tables.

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
- Reproduce: `<scratch>/audit3-bc-dataset/layouttest` (made by a 10-line script in this audit), `bc-dataset build --input layouttest --out x --state data/state`.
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

All in `<scratch>/audit3-bc-dataset/` (scratch, not committed):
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
| cc246fe | D-61, D-62: placeholder unit files left out (a decision for Andrew then; he kept the default on 2026-11-19, D-71); steps 9 and 15 (in part). Not audited |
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
