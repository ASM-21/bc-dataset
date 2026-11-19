# First run checklist

What a human checks after the first real run in GitHub Actions (CLAUDE.md A10). The first part comes from the template and applies to every repo; the second is for this repo's build workflow.

## From the template

1. CI: open the Actions tab after the first push and confirm the `ci` workflow ran `make verify` and passed. Assumed, not verified from this sandbox: that the ubuntu-latest runner image provides `make` and `node`. If `make` is missing the job fails at once; if `node` is missing, `make test` skips JavaScript tests with a note, or fails if the repo has JavaScript tests.
2. Action pins: the three action SHAs in docs/MAINTAINING.md were checked with `git ls-remote` on 2026-10-19. Confirm each step in the first run log shows the same commit. No line is marked `# SHA UNVERIFIED`.
3. Keepalive: run the `keepalive` workflow once by hand (Actions tab, "Run workflow", default branch). On an active repo it should print "keepalive: not needed" and make no commit.
4. Keepalive assumption, unverified: the GitHub docs read on 2026-10-19 say scheduled workflows are disabled after 60 days without "repository activity", but do not say whether a push made with the workflow's GITHUB_TOKEN counts. Once the repo has been quiet for about 50 days, check in the Actions tab that a keepalive commit appeared and that scheduled workflows are still enabled. If they were disabled, re-enable them by hand and record it in docs/DECISIONS.md.
5. Keepalive push permission: the first time the keepalive commits, confirm the push succeeded. If branch protection blocks the bot, allow it or switch the job to open a pull request instead.
6. Issue forms: confirm "Report a wrong value" appears under New issue and blank issues are offered only to maintainers. Create the label `wrong-value` in the repo, since an issue form does not create missing labels.
7. Failure issues: the first time a pipeline gate fails, confirm exactly one issue was opened for its failure key, and that a second failure updated that issue instead of opening another.
8. Social preview: upload `.github/social-preview.png` in the repo settings and check it in a link preview.

## This repo

The `build` workflow (.github/workflows/build.yml) is designed so that a failed run changes nothing: it commits only after every gate passed, and it never publishes unless the repository variable `BC_DATASET_PUBLISH` is `true`.

9. Labels: create the label `pipeline-failure`, which the build workflow puts on failure issues.
10. First build run: run `build` by hand (Actions tab, "Run workflow") without "force". Expected, while BCData on Forgejo is still at 8644713 (the commit the committed outputs come from, D-68): it prints `changed=false` after one `git ls-remote` and fetches nothing. Do not tick "force" while LATEST.json holds the hashes of the zips handed to the sibling tools: a forced run rebuilds the same commit, and its zips differ in bytes (the retrieval time is inside), so it would rewrite those hashes. If Forgejo has moved, the run fetches the newest version per region, builds en, jp, kr and tw, and commits only if every gate passes; open that commit and check that `samples/` and the README row counts moved to the new versions. Record what you saw in docs/DECISIONS.md.
11. Determinism on the runner: run `build` with "force" twice. The second run must make no commit.
12. Row counts: the run log prints rows per table per region. Compare with README.md "Example output". They must be equal for the same source commit.
13. Scheduled runs: after a day, confirm the twice-daily schedule ran `upstream --source forgejo` and, if Forgejo had not moved, printed `changed=false` without fetching. If a run stopped with exit code 4 (HTTP 403 or 429 from Forgejo), do not rerun at once (docs/LIVE_DATA.md).
14. Gate thresholds (OQ-22): when the source does change, read the `validate` output. If a gate fails only because a normal game update added many units or changed many stats, adjust the threshold in src/bc_dataset/validate.py with a line in docs/DECISIONS.md, and rerun.
15. Publishing: only after Andrew has told fieryhenry (D-3, D-13), set the repository variable `BC_DATASET_PUBLISH` to `true` and run `build` with "force". Check that one release per region appeared, tagged like `en-15.6.1`, with the zip and SHA256SUMS, that the `sha256sum` of the downloaded zip equals `SHA256SUMS` and `LATEST.json`, and that `LATEST.json` now has `asset_url` values and `published: true`. Then try `bcds.load("units")`. Note: a forced run builds new zips, whose hashes differ from the four zips of the final build job that were handed to the sibling tools (D-68); if those exact zips should become the releases, Andrew decides how (upload those files, or have the sibling tools take the new hashes).
16. Forgejo is the build's source since D-68 (fieryhenry agreed on 2026-11-09, D-57); no variable turns it on or off. The GitHub copy is used only by hand (`fetch --source github-mirror`), never by the scheduled build.
17. After a run that brings new game data: rerun `bc-dataset crosscheck` with `--input` (docs/MAINTAINING.md) and check that `map_links` still finds the links in registry/stage_families.yml, and that Map_option.csv still has the layout the `stage_maps` indices expect (D-45). A new layout shows as a sharp drop in the star comparison.
