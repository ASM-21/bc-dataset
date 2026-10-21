Status: STAGE 1 COMPLETE

# Progress

- Stage: 1 (recon), complete on 2026-10-21. Verdict: GO WITH CHANGES.
- Milestone: none (Stage 2 has not started).

## Done
- docs/RECON.md covers sources, reachability with dates, BCData layout, the column mapping cross-check, licences, and the overlap and name checks.
- docs/OPEN_QUESTIONS.md lists OQ-1 to OQ-14.
- docs/DECISIONS.md lists D-1 to D-12. The ones marked "for Andrew" need his choice.
- docs/STAGE1_REPORT.md has the verdict, evidence table, decisions and Stage 2 estimate.

## Next
- Andrew answers the decisions in STAGE1_REPORT.md: Forgejo access, publishing without a licence, unmapped columns, battlecatsinfo overlap, ID base and name.
- The orchestrator merges the bc-template files.
- Then Stage 2, starting at M1.

## Blockers
- From this sandbox, git.battlecatsmodding.org, codeberg.org and battlecats.miraheze.org are blocked. The first live data run must happen in GitHub Actions after D-2.
- GitHub repository search is unavailable here, so the name collision check was partial.

## Resume prompt
"Read CLAUDE.md, docs/SPEC.md, docs/PROGRESS.md, docs/STAGE1_REPORT.md and docs/DECISIONS.md. Andrew's decisions: <fill in>. Run Stage 2 milestone M1 only, building against the fieryhenry/BCData GitHub copy (pinned commit ce139aac2d644ecca895e90fc1151f8f1729ae74) as the data source."
