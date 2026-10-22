Status: STAGE 2 IN PROGRESS

# Progress

- Stage: 2 (build). Andrew's decisions of 2026-10-21 are recorded as D-13 in docs/DECISIONS.md.
- Milestone: M1 done, M2 core done, M3 next.

## Done
- M1: template demo removed; registry/columns.yml with line-level citations; table schemas generated from the registry (`make registry-schemas`); data dictionary; SYNTHETIC fixtures; golden-case harness; tests.
- M2: pipeline in src/bc_dataset (build, validate gates, release dry run, samples, state, cross-check). Real build of the BCData GitHub copy at ce139aac (en, kr, tw 14.7.0; jp 15.0.0) passes every gate. samples/, data/state/ and LATEST.json committed from it.

## Next
- M3: build.yml workflow (dry run, publish gated off), bcds.py helper, examples/.
- M4: README and docs, ACCURACY, HUMAN_VERIFICATION, FIRST_RUN and LAUNCH checklists, 5-record self-check, ship-check.

## Blockers
- None for the build. Forgejo, Codeberg and the Miraheze wiki are blocked from this sandbox (see docs/RECON.md).

## How the committed real outputs were made
The BCData GitHub copy was cloned (sparse, blobless) at ce139aac2d644ecca895e90fc1151f8f1729ae74 into a scratch folder on 2026-10-22, then:
`bc-dataset build`, `validate`, `release --latest LATEST.json`, `samples`, `save-state` (see docs/MAINTAINING.md).

## Resume prompt
"Read CLAUDE.md, docs/SPEC.md, docs/PROGRESS.md and docs/DECISIONS.md. Continue Stage 2 from the milestone named in docs/PROGRESS.md."
