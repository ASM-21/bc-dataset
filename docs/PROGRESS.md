Status: STAGE 3 COMPLETE; D-77 merged with D-78 (2026-12-04)

## 2026-12-04: D-77 merged behind D-78

- What: the jp 16.0.x Map_option.csv fix (D-77, audit 6: ship) is merged, with one workflow change (D-78): until the first release exists, only the launch run commits. Scheduled runs build and validate the newest Forgejo version, which ends the daily red build on the 21-cell header, but leave the 8644713 state in place so the D-72 launch can still run.
- Why: the launch run of 2026-12-02 (run 46803890736) passed and matched data/handover but published nothing, since `BC_DATASET_PUBLISH` is unset and only Andrew can set it.
- Checked: `make verify` and `make ship-check` pass; new test `test_until_the_first_release_only_the_launch_run_commits`.
- Unverified: the first scheduled run after the merge (its gate report for 2e46e56). Not audited in a fresh session.
- Next: Andrew sets `BC_DATASET_PUBLISH` (after telling fieryhenry, D-3), then the launch run pinned to 8644713 (FIRST_RUN_CHECKLIST item 15).

## Audit 6 (delta 63c1dd8..65f79b6, branch duet/jp16-layout) done (2026-12-01)

- Verdict: ship (merge the branch) after Andrew's launch-order choice in D-77. Blocker 0, major 0, minor 1 (open by design: the StageName guard counts end markers per file, not per line; D-77 records why), notes 3. No fix was needed. Report: the "Audit 6" section at the top of docs/AUDIT.md.
- Checked: `make verify` (486 passed, 20 skipped) and `make ship-check` pass; the parser's new header equals the 2e46e56 survey's 21-cell header and reads the same cells as before for every older layout; the new cell is neither read nor published; six planted defects were each caught by a test; no committed table, sample, claim, data/handover or launch-path file changed; the D-77 and progress claims hold against both surveys.
- Next: Andrew's launch-order choice (D-77, last item); merge; read the gate report of the first live build of 2e46e56; a source for OQ-35; a per-line marker count in the survey (A6-m1).
- Resume prompt: "Read CLAUDE.md, docs/PROGRESS.md (this section) and docs/AUDIT.md Audit 6. After Andrew's D-77 choice and the merge, read the gate report of the first live build of Forgejo 2e46e56."

## BCData on Forgejo 2e46e56: jp 16.0.x layout (2026-11-30, branch duet/jp16-layout, audited in audit 6)

- Why: the scheduled build (Actions run 46473166181) stopped with exit code 2, published nothing and opened issue #1. Forgejo moved from 8644713 to 2e46e56 (en, kr and tw 15.7.1; jp 16.0.0 to 16.0.3), and jp 16.0.x's Map_option.csv has a 21-cell header. Source: the survey of the new folders (bc-suite-wip run 46514426956), compared with the survey of 8644713 (run 43016863661). Decision D-77.
- What changed (commits 89aefe1, c41606f and the docs commit that adds this section):
  - Map_option.csv: the 21-cell header (`上限拡張指定` before `マップ名`) is a known layout. The star cells are read by name and do not move, so a jp 16.0.x build reads the same stars as before. `上限拡張指定` is UNKNOWN (OQ-35), not read and not published. Any other new layout still stops the build.
  - StageName files: no change to reading. en, kr and tw StageName_RND and StageName_RR lost the empty fields after their end markers; names are read by position up to the marker, so that changes nothing. StageName_RPR_ja grew (5 lines, 78 RPR stage files) but RPR stays unpublished (OQ-32). New guard: a name file with more end markers than lines stops the build; no file in the 62 surveyed folders trips it.
  - Registry: `raw_index_by_layout` gains `'21'` for the five Map_option.csv columns; the not-published reason names the new cell. Registry schema description and docs/DATA_DICTIONARY.md follow.
  - Tests first: tests/test_jp16_layout.py (19 test cases, SYNTHETIC copies of the fixture with the surveys' header and field counts); two existing tests' expected layout sets gained the 21-cell layout.
- Not changed: the launch path (`match-tables`, `require_same_tables`, data/handover, build.yml), and every committed table, sample, state file and claim.
- `make verify` and `make ship-check` pass (2026-11-30, PYTHONPATH=src, PY=python3).
- Audited in audit 6 (2026-12-01, see above). Unverified here: whether a 2e46e56 build passes the row-count, changed-share and regions gates and the workflow's final `make verify` (no raw game files in this sandbox). The next live build of 2e46e56 is the real test. en, kr and tw 15.7.0 were not surveyed.
- For Andrew, before merging: once a scheduled run builds 2e46e56 and commits, the D-72 launch run (tables equal to the 8644713 handover) can no longer pass: at HEAD the versions differ from data/handover, and pinned to 8644713 the version gate refuses an older version than the committed state. Either launch from 8644713 first (`commit` = 8644713249966c10a880e056c2f3e58fe21cd4a3) and merge this branch after, or decide a new handover from 2e46e56 (D-77, last item). Until the branch is merged, the daily build keeps stopping safely on the 21-cell header.
- Next: Andrew's choice above; merge duet/jp16-layout; a delta audit of 63c1dd8..HEAD; then the next live build of 2e46e56 and a read of its gate report.
- Resume prompt: "Read CLAUDE.md, docs/PROGRESS.md (this section), docs/DECISIONS.md D-77 and docs/LIVE_DATA.md. Run a Stage 3 delta audit of 63c1dd8..duet/jp16-layout, then read the gate report of the first live build of Forgejo 2e46e56."

## Audit 5 (a06b9be..8ea0790, before going public) done (2026-11-26)

- Verdict: push public now. Blocker 0, major 0, minor 4 (all fixed: ad4e703, 2bada4d), notes 4 (1 fixed in 2efa6bd, 3 open). Report: the "Audit 5" section at the top of docs/AUDIT.md.
- Fixed: until a first release exists, only a run with `require_same_tables` publishes (A5-m1); the git version check fails closed (A5-m2); no sandbox paths in tracked files, with a test (A5-m3); "the orchestrator" (the AI session that coordinates the build) and bc-suite-wip (Andrew's private workspace repository) are explained (A5-m4); D-76 and OQ-5 wording (A5-n1).
- Checked: data/handover equals the four zips' own `_versions` tables byte for byte, and each row gives its zip CSV's sha256 and rows; the `_columns` star cells the code now writes for the four zip versions (1, 3, 4, 5, 6) equal a re-derivation from the survey's Map_option.csv headers.
- No table changed. `make verify` and `make ship-check` pass from a fresh clone.
- Next: Andrew's items in the Audit 5 section (labels, settings, the first run without force, then the launch run of FIRST_RUN_CHECKLIST item 15).

## After audit 4: Andrew's decisions applied (2026-11-25)

- Done, as builder changes after audit 4 (decisions D-69 to D-75; rows under "Post-audit changes (2026-11-25)" in the Audit 4 section of docs/AUDIT.md). Not audited.
  - A4-m6 (D-69, 1745408): `_columns` gives the real cell and `raw_header`; Stage_option.csv and Charagroup.csv layout moves stop the build.
  - A4-m7 (D-70, 768dcb4): 10 stale regional differences pruned; `validate` warns about stale ones.
  - D-61 settled (D-71, 0e2fc27).
  - Releases (D-72, 6f3c426): a fresh build at launch, which must hold the handed-over tables (`match-tables`, input `require_same_tables`, data/handover).
  - OQ-34 (D-73, 84a6419): BCU waits for the first respawn cell when it is not below the second; status unchanged; human step 19.
  - Audit notes (D-74) and two reads a day (D-75), in 6f3c426: git 2.44 check; build.yml once a day at 05:41 UTC. bc-changes must move its own schedule to once a day at 17:41 UTC for the total to be two (its repo, not changed here).
- No table changed and nothing was rebuilt. The launch build (FIRST_RUN_CHECKLIST item 15) writes the new `_columns` and PROVENANCE text into the release zips.
- `make verify` and `make ship-check` pass from a fresh clone (see the commit that adds this section).
- Open: the human items of audit 4 (OQ-34 in game as step 19; Heracrist OQ-5 in game, the wiki part done in D-76; jp unit 740 closed in D-76); A3-m3, A3-m4 and A3-m5 as before (D-74).
- Wiki readings of 2026-11-26 folded in (D-76): jp 740 is English-exclusive (D-61's readings; audit 4 item closed); Heracrist's en, kr and tw rows are a `template match`. Status of `form_count` unchanged.
- Resume prompt: "Read CLAUDE.md, docs/SPEC.md, docs/PROGRESS.md (this section), docs/DECISIONS.md D-69 to D-76 and docs/AUDIT.md (Audit 4). Run a Stage 3 delta audit of a06b9be..HEAD before the launch build."

## Audit 4 (delta audit of 5b30c99..f48d1eb) done (2026-11-25)

- Verdict: ship. Blocker 0, major 0, minor 7 (5 fixed in c3e30d6, a745a49, 9bcd654, df5d77a; 2 open). Report: the "Audit 4" section at the top of docs/AUDIT.md.
- The four zips handed to the sibling tools are sound: an independent re-derivation from the live raw files (audit-rederive run 44680041847) matched every compared table in all four regions with 0 differences, and 24 of 24 seeded records (seed 20261119).
- Open: A4-m6 (the zips' `_columns` gives the 17-cell raw_index for the `stage_maps` star columns; needs a decision and a rebuild), A4-m7 (10 stale entries in registry/regional_differences.yml). Human items: jp unit 740 wiki check, OQ-34, Heracrist (OQ-5).
- D-61: Andrew chose the default on 2026-11-19 (orchestrator's note); recorded on 2026-11-25 in D-61 and D-71.
- `make verify` and `make ship-check` pass from a fresh clone after the audit's commits.

## Live-data increment done; ready for a delta audit

- Done (D-68, commit 9206346): the repo's samples, state, LATEST.json, battlecatsinfo check files and claims are the final live build (bc-suite-wip run 43124596021 at 9d8aafd, in Andrew's private workspace repository; BCData on Forgejo at 8644713: en, kr and tw 15.6.1, jp 15.7.2), whose repo.patch was applied unchanged; its four zips are the ones handed to the sibling tools, and LATEST.json holds their hashes with published: false. The every-version check on the same commit built and validated all 55 folders (run 43124610164). The scheduled build asks and fetches from Forgejo (`upstream --source forgejo`, then `fetch --source forgejo --select newest`); publishing stays off.
- The D-68 commit was first made on 2026-11-15, lost when the workspace was reset (the repo was restored from its backup at 9d8aafd), and redone on 2026-11-19 from the same run outputs, each fact checked again.
- `make verify` and `make ship-check` pass from a fresh clone of 9206346 (2026-11-19).
- Not audited. The last audit (audit 3) audited eb96afa and committed its fixes and report up to 5b30c99. Every commit after that is unaudited: the live-data increment (a8bc79d..HEAD) and, before it, the post-audit commits of D-53 to D-56 (5b30c99..a8bc79d).

Commits since the last audit (5b30c99):

| Commit | Change | Decisions |
|---|---|---|
| 674a086 | battlecatsinfo counts as a consistency check, not a second source | D-53 |
| b584f08 | AUDIT.md post-audit rows for audit 3; progress note | none (docs) |
| f4ff6ec | Wiki sample of 2026-11-06 recorded; `wiki_sample` counts as a second source with the asterisk | D-54 to D-56 |
| a8bc79d | AUDIT.md: post-audit row names the wiki sample commit | none (docs) |
| 1d3b593 | `fetch --source forgejo` by git, and `survey` | D-58, D-59 |
| 62d9142 | Form count from nyankoPictureBookData.csv; wiki form count cases | D-60 |
| cc246fe | Placeholder unit files left out; step 9 done, step 15 partly | D-61, D-62 |
| 7be7040 | BCData credit and licence evidence; docs/LIVE_DATA.md with the Actions commands | D-57 |
| 2691081 | Wiki enemy numbering reworded; D-55 confirmed by Andrew | D-55 |
| 0e28022 | Map_option.csv read by its header row; `build --folder` | D-63, D-64 |
| 1fb7962 | Wiki results of 2026-11-09 and 2026-11-11 folded in | D-65 |
| 77cdf99 | AUDIT.md: post-audit rows for the live-data increment | none (docs) |
| 9d8aafd | Form count bounded by the stat file's rows; placeholders by listed forms; RND link; live comparison explained | D-66, D-67 |
| 9206346 | The repo moves to the live data; the scheduled build reads Forgejo | D-68 |
| the commit adding this section | This section; AUDIT.md post-audit rows for 9d8aafd and 9206346 | none (docs) |

Where to look first:
- src/bc_dataset/fetch.py (Forgejo by git only: one shallow, blobless fetch, a sparse checkout of the parser's files, 403 or 429 stops with exit code 4) and the `upstream` command in src/bc_dataset/cli.py.
- src/bc_dataset/survey.py (no values in its output, D-59).
- `rawio.map_option` (Map_option.csv read by its header row, D-63).
- `build.form_count` (picture book count, bounded by the stat file's rows, D-60, D-66).
- `build.is_placeholder` (D-61, refined in D-66).
- D-67, the explanation of every item of the battlecatsinfo comparison below 100%; check it against registry/checks/battlecatsinfo_crosscheck.yml and battlecatsinfo_stage_crosscheck.yml.
- docs/LIVE_DATA.md (the Actions jobs whose outputs the repo now holds).

Open:
- D-61 (placeholder units left out): settled on 2026-11-19, Andrew kept the default (D-71).
- Heracrist (471), OQ-5: 2 forms in en, kr and tw 15.6.1, 3 in jp 15.7.2.
- OQ-32: stage family RPR (new in 15.6.0) is not published.
- OQ-33: unit file cells 117 and 118 (from 15.6.0) are UNKNOWN and not published.

Resume prompt: "Read CLAUDE.md, docs/SPEC.md, docs/PROGRESS.md (this section), docs/DECISIONS.md D-53 to D-68 and docs/LIVE_DATA.md. Run a Stage 3 delta audit of 5b30c99..HEAD, with weight on the live-data increment a8bc79d..HEAD (D-57 to D-68)."

## L2, after the live build (2026-11-12)

- Live build (run 43120088043) passed every gate in all four regions; every-version check (run 43120101880) built 45 of 55 folders. Fixed: the stat file's rows bound the form count, with the gap recorded (D-66), which makes the 10 failing folders buildable; placeholders compared by listed forms (jp 15.7.2 unit 740, D-66); RND's map link holds on the live data (D-67). D-67 explains the items of the battlecatsinfo comparison below 100%, except three stage items that audit 4 added to it (A4-m3).
- The live check files are committed. The repo's tables, samples, state and claims move to the live data with the final build job's patch (docs/LIVE_DATA.md job 4); until then samples/ and data/state/ still hold the 14.7.0 build.
- Next: the orchestrator runs job 4 (and job 3 again, to confirm all 55 folders build); apply repo.patch, `make claims`, update the README scope caveat and data version text, commit.

## Live data increment, milestone L2 (from 2026-11-11)

- Survey read (bc-suite-wip run 43016863661, 55 folders at Forgejo 8644713). Layout changes and parser decisions: D-63. The one change to cells the dataset reads, Map_option.csv's star cells (17, 18, 19 and 20-cell layouts), is handled by reading the file by its header; unknown headers stop the build. `build --folder` and an every-version parser check (D-64, docs/LIVE_DATA.md job 3).
- Wiki results folded in (D-65): steps 15, 16 (second map), 17 and 18 done; OQ-30 settled for names, OQ-28 partly; Labyrinth item of audit 2 settled; trigger and Ms. Sign notes in the column meanings (table schema 1.3.3); D-61 wiki check recorded; two name differences wait for the live build's name_checks.csv.
- Next: the orchestrator runs docs/LIVE_DATA.md job 2 (and job 3 if wanted). Then: read the gate reports and the battlecatsinfo comparison (which shows whether cells in the newer unit and enemy files moved, D-63), fix what they show, then claims, samples and docs from the live build, and the dev-only release zips.
- Not audited.
- Resume prompt: "Read CLAUDE.md, docs/PROGRESS.md, docs/LIVE_DATA.md and docs/DECISIONS.md (D-57 on). Continue L2 with the live build outputs in <path>."

## Live data increment, milestone L1 (2026-11-09 to 2026-11-11)

Prompt: the orchestrator's live-data increment, after fieryhenry agreed on 2026-11-09 to automated fetches from his Forgejo and to published derived tables with credit (D-57). Decisions D-57 to D-62.

- Done: `bc-dataset fetch --source forgejo` (D-58), `bc-dataset survey` (D-59), with tests on a local file:// repository and on the fixtures; credit line in README, NOTICE and each release README; licence evidence in RECON and DECISIONS; form count from nyankoPictureBookData.csv (D-60, HUMAN_VERIFICATION step 3 done, Heracrist open); placeholder units left out (D-61, for Andrew then, settled on 2026-11-19 by D-71; step 9 done); step 15 partly (D-62); D-55 confirmed by Andrew; the wiki enemy numbering reworded (Enemy Release Order adds 2, version pages do not). Outputs rebuilt from the same fetch of ce139aac. BC_DATASET_PUBLISH stays unset.
- The Actions commands for the survey and the live build, and what to commit back: docs/LIVE_DATA.md.
- Next: L2 after the orchestrator sends the survey output: parser changes per version with sources (Map_option.csv's newer layout first), the live build of the newest version per region, dev-only release zips, claims and docs. Then the wiki results sent on 2026-11-11 (steps 15 to 18, the Labyrinth item, two semantics notes, two name differences to check in the live data, step 16 on RN map 0).
- Not audited. `make verify` and `make ship-check` pass from a fresh clone (see the commit that adds this section).
- Resume prompt: "Read CLAUDE.md, docs/SPEC.md, docs/PROGRESS.md, docs/LIVE_DATA.md and docs/DECISIONS.md (D-57 on). Continue the live-data increment at L2 with the survey output in <path>."

# Progress

## Wiki sample recorded (2026-11-09)

- HUMAN_VERIFICATION steps 1, 2, 4, 5, 16 and the Axe Cat part of step 8, done on 2026-11-06 by the orchestrator through Andrew's Chrome, are recorded: sheets in registry/checks/, decisions D-54 to D-56. Labels: cross-checked\* 20, single-source 262; registry status stays single-source. D-55 (stage spawn rule): default applied, confirmed by Andrew on 2026-11-11. Listed under "Post-audit changes" in the Audit 3 section of docs/AUDIT.md; not audited.
- Next: more wiki results (steps 3, 9, 15, 17, 18 and audit 2's Labyrinth item) as the orchestrator sends them.

## After audit 3 (2026-11-05)

- D-53: battlecatsinfo counts as a consistency check, not a second source (its issue 50; Andrew's rule of 2026-10-31). Every former cross-checked\* entry (108) is single-source. Commit 674a086, listed under "Post-audit changes" in the Audit 3 section of docs/AUDIT.md; not audited. `make verify` and `make ship-check` pass from a fresh clone.

## Stage 3 audit 3 (increment 2), complete on 2026-11-03

- Verdict: ship after the listed fixes (all committed). Details: docs/AUDIT.md, section "Audit 3: increment 2".
- Findings: 0 blockers, 2 major, 5 minor. Fixed: A3-M2 (a newer Map_option.csv layout passed every gate with wrong star values; da0528e), A3-M1 (the keys carrying the single-source map link were labelled cross-checked*; README counts now 108 and 174; e8db5f2), A3-m1 and A3-m2 (README wording and claim markers; 0818d9e). Open: A3-m3 (no range or changed-share gate on the new tables), A3-m4 (RB and EX links rest on 1 and 2 informative maps), A3-m5 (unused claim producer warnings).
- 20 random records (seed 20261102, 14 from the new tables or star_code) re-derived from raw BCData at ce139aac: 20 of 20 match. Both battlecatsinfo check files reproduced exactly.
- `make verify` and `make ship-check` pass from a fresh clone of 0818d9e.
- Next: the checks under "Needs a browser or a human" in docs/AUDIT.md (Audit 3); Andrew's decision on whether bc-counters may key restriction logic on the single-source map link.
- Resume prompt: "Read CLAUDE.md, docs/SPEC.md, docs/PROGRESS.md and docs/AUDIT.md (Audit 3). Apply Andrew's decisions on the open audit items."

## Stage 2 increment 2 (started 2026-11-02)

Prompt: the orchestrator's "second Stage 2 increment", on Andrew's decision of 2026-11-02 (bc-counters gate 1): stage restrictions with a sourced link to stage_id, enemy abilities and immunities, enemy star value, star (crown) multipliers per map, stage family labels. Decisions D-43 to D-50.

- M1 and M2 (one commit): registry entries, schemas (table schema 1.3.0, state summary 1.2.0), registry/stage_families.yml, tests and SYNTHETIC fixtures, then the build of `stage_families`, `stage_maps`, `stage_restrictions`, `unit_groups`, `unit_group_members`, `enemy_abilities` and `enemies.star_code`, and the real outputs rebuilt from the fetch of ce139aac retrieved 2026-10-30T21:02:13Z. They landed together because the new `enemies` column makes the committed samples invalid until they are rebuilt, and the sample tests need non-empty new tables. `make verify` passes.
- M3 done: `bc-dataset crosscheck` compares enemy abilities, star_code, star levels, stage restrictions and unit groups with battlecatsinfo at 4baf8c1b, and with `--input` writes the map-number link evidence (`map_links`); both check files in registry/checks/ regenerated (old sections unchanged). Key gates cover the new foreign keys and the stage_maps and stage_families families. Decisions D-43 to D-51, OQ-27 to OQ-31. `make verify` passes.
- M4 done: README, ACCURACY (status table rows and caveats `map-link-single-source`, `star-application-disputed`), ID_SCHEME (keys, map-number link rule, how rules combine, star levels), HOW_COLUMNS_WERE_CONFIRMED, HUMAN_VERIFICATION steps 15 to 18, OPEN_QUESTIONS OQ-27 to OQ-31, CHANGELOG, MAINTAINING, FIRST_RUN_CHECKLIST, NOTICE, ROADMAP, claims for every new number, the 5-record self-check of the new fields (docs/SELF_CHECK.md, "Increment 2"; 5 of 5 match) and docs/STAGE2_REPORT.md section "Increment 2". ship-check: `allowed_large_files` for registry/columns.yml (D-52).
- `make verify` and `make ship-check` pass from a fresh clone of a352030 (2026-11-02). The audit of this increment has not been run. The self-check is not the audit.
- Next: the Stage 3 audit of increment 2; human tasks in docs/HUMAN_VERIFICATION.md steps 15 to 18; Andrew's decision on the single-source map link for bc-counters (STAGE2_REPORT, Increment 2, section 5).
- Resume prompt: "Read CLAUDE.md, docs/SPEC.md, docs/PROGRESS.md, docs/STAGE2_REPORT.md (Increment 2) and docs/DECISIONS.md (D-43 on). Run the Stage 3 audit of the second increment."

## After audit 2 (2026-10-31)

- Andrew's suite-wide decision D-41 applied: `cross-checked*` while independence is unproven (`independence_unproven` in the registry and `_columns`; table schema 1.2.0).
- Audit 2 open items A2-m1, A2-m3 and A2-m4 handled with conservative defaults (D-42); robots.txt capture hash confirmed (RECON 3b). Commits are listed in docs/AUDIT.md, "Post-audit changes". These changes have not been audited.
- Outputs were rebuilt from audit 2's fetch of ce139aac (retrieval time 2026-10-30T21:02:13Z unchanged).

## Stage 3 audit 2 (increment), complete on 2026-10-31

- Verdict: ship after the listed fixes (both committed). Details: docs/AUDIT.md, section "Audit 2: increment".
- Findings: 0 blockers, 1 major, 5 minor. Fixed: A2-M1 (13 stages with a three-digit stage number per region were silently dropped, bd23848; stage row counts in README changed), A2-m2 (Forgejo message, 8b498f6). Open: A2-m1, A2-m3, A2-m4, A2-m5.
- 20 random records (seed 20261030, 13 from the increment) re-derived from raw BCData at ce139aac: 20 of 20 match. A whole-table re-reading of every stage file matches the fixed build with 0 differences.
- `make verify` and `make ship-check` pass from a fresh clone after the fixes.
- Next: the wiki and human checks listed under "Needs a browser or a human" in docs/AUDIT.md; Andrew's call on A2-m1 and A2-m4.
- Resume prompt: "Read CLAUDE.md, docs/SPEC.md, docs/PROGRESS.md and docs/AUDIT.md (Audit 2). Apply Andrew's decisions on the open audit items."

## Stage 2 increment (started 2026-10-23)

Prompt: the orchestrator's "Stage 2 increment" (M1 to M4 of CLAUDE.md section 9), on Andrew's instruction of 2026-10-22 to build everything in the v1 spec.

- M1 done (4f6a8da): recorded source rule `verification_rule` in registry/columns.yml; nyanko does not count (D-29, Andrew 2026-10-23); form-count and duplicate-name rules kept (D-30, D-31); m2 wording fixed.
- M2 done (c26055e): `stages` and `stage_spawns` tables, stage names in `names`, stage cross-check against battlecatsinfo (registry/checks/battlecatsinfo_stage_crosscheck.yml), raw format errors name the file (m5), schema 1.1.0. Real outputs rebuilt from the BCData GitHub copy at ce139aac.
- M3 done (e57e70d): `bc-dataset golden` prints a note with no cases and a pass/fail/waiting summary (m9); build.yml has a fixtures dry-run job (m10).
- M4 done (5d5dd6e, c17be76 and the final commit): docs for stages, the source rule, golden version rule and robots.txt evidence; self-check of 5 new records; Increment section in docs/STAGE2_REPORT.md. `make verify` and `make ship-check` pass (2026-10-30).
- Next: the Stage 3 audit of this increment; human tasks in docs/HUMAN_VERIFICATION.md (steps 1, 2 and 4 first).
- Not published, with reasons recorded in M4 docs: `in_cat_guide` and rarity names (no second source).
- The audit of this increment was run afterwards (Stage 3 audit 2, above).
- Resume prompt: "Read CLAUDE.md, docs/SPEC.md, docs/PROGRESS.md and docs/STAGE2_REPORT.md (Increment). Run the Stage 3 audit of the increment."

## Stage 3 (audit), complete on 2026-10-23

- Verdict: ship after the listed fixes. Details, evidence and reproduction steps: docs/AUDIT.md.
- Findings: 0 blockers, 3 major, 10 minor. Fixed: M1 (installed CLI, 5aced41), M2 (LATEST.json hash of published tags, b8153f8), caveats for M3 and m1 (7fd9624).
- 20 random rows (seed 20261023) re-derived from raw BCData at ce139aac: 20 of 20 match.
- `make verify` and `make ship-check` pass after the fixes.
- Next: Andrew decides M3 (nyanko as a source and the `cross-checked` labels), m2 (form-count and name rules) and m8 (golden cases against an old data version); players run docs/HUMAN_VERIFICATION.md.
- Resume prompt: "Read CLAUDE.md, docs/SPEC.md, docs/PROGRESS.md and docs/AUDIT.md. Apply Andrew's decisions on the open audit items."

## Stage 2 (build)

- Stage: 2 (build), complete on 2026-10-22. Andrew's decisions of 2026-10-21 are recorded as D-13 in docs/DECISIONS.md.
- Milestone: M1 to M4 done. `make verify` and `make ship-check` pass, including from a fresh local clone.
- The Stage 3 audit has not been run. docs/SELF_CHECK.md is the 5-record self-check only.

## Done
- M1: template demo removed; registry/columns.yml with line-level citations; table schemas generated from the registry (`make registry-schemas`); data dictionary; SYNTHETIC fixtures; golden-case harness; tests.
- M2: pipeline in src/bc_dataset (build, validate gates, release dry run, samples, state, cross-check, golden). Real build of the BCData GitHub copy at ce139aac (en, kr, tw 14.7.0; jp 15.0.0) passes every gate. samples/, data/state/, LATEST.json and registry/checks/ committed from it.
- M3: .github/workflows/build.yml (twice a day, fails closed, publishing gated by BC_DATASET_PUBLISH), bcds.py, examples/.
- M4: README, ID_SCHEME, ACCURACY, HOW_COLUMNS_WERE_CONFIRMED, FAQ, HUMAN_VERIFICATION with check sheets, FIRST_RUN and LAUNCH checklists, MAINTAINING, NOTICE, ROADMAP, CHANGELOG, issue form "Propose a column meaning", self-check, docs/STAGE2_REPORT.md.

## Next
- Stage 3 audit by a fresh session.
- Human tasks in docs/HUMAN_VERIFICATION.md; Andrew's decisions in docs/STAGE2_REPORT.md.

## Blockers
- Forgejo, Codeberg and the Miraheze wiki are blocked from this sandbox, so no wiki check and no live upstream data (see docs/RECON.md).

## How the committed real outputs were made
The BCData GitHub copy was cloned (sparse, blobless) at ce139aac2d644ecca895e90fc1151f8f1729ae74 into a scratch folder on 2026-10-22 at 00:33:32Z (rebuilt in the Stage 3 audit 2 from a clone retrieved at 2026-10-30T21:02:13Z, D-27), then: `bc-dataset build`, `validate`, `release --latest LATEST.json`, `samples`, `save-state`, and `crosscheck` against battlecatsinfo at 4baf8c1b (see docs/MAINTAINING.md).

## Resume prompt
"Read CLAUDE.md, docs/SPEC.md, docs/PROGRESS.md, docs/STAGE2_REPORT.md and docs/DECISIONS.md. Run Stage 3, the independent audit, as your prompt defines it."
