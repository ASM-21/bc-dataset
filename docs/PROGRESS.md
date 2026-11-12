Status: STAGE 3 COMPLETE

## L2, after the live build (2026-11-12)

- Live build (run 43120088043) passed every gate in all four regions; every-version check (run 43120101880) built 45 of 55 folders. Fixed: the stat file's rows bound the form count, with the gap recorded (D-66), which makes the 10 failing folders buildable; placeholders compared by listed forms (jp 15.7.2 unit 740, D-66); RND's map link holds on the live data (D-67). Every non-100% item of the battlecatsinfo comparison is explained in D-67.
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

- Done: `bc-dataset fetch --source forgejo` (D-58), `bc-dataset survey` (D-59), with tests on a local file:// repository and on the fixtures; credit line in README, NOTICE and each release README; licence evidence in RECON and DECISIONS; form count from nyankoPictureBookData.csv (D-60, HUMAN_VERIFICATION step 3 done, Heracrist open); placeholder units left out (D-61, for Andrew; step 9 done); step 15 partly (D-62); D-55 confirmed by Andrew; the wiki enemy numbering reworded (Enemy Release Order adds 2, version pages do not). Outputs rebuilt from the same fetch of ce139aac. BC_DATASET_PUBLISH stays unset.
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
