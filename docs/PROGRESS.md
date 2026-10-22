Status: STAGE 2 COMPLETE

# Progress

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
The BCData GitHub copy was cloned (sparse, blobless) at ce139aac2d644ecca895e90fc1151f8f1729ae74 into a scratch folder on 2026-10-22 at 00:33:32Z, then: `bc-dataset build`, `validate`, `release --latest LATEST.json`, `samples`, `save-state`, and `crosscheck` against battlecatsinfo at 4baf8c1b (see docs/MAINTAINING.md).

## Resume prompt
"Read CLAUDE.md, docs/SPEC.md, docs/PROGRESS.md, docs/STAGE2_REPORT.md and docs/DECISIONS.md. Run Stage 3, the independent audit, as your prompt defines it."
