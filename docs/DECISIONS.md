# Decisions log

Entries marked "for Andrew" need his explicit choice before Stage 2. Each one names the conservative default that Stage 2 will follow if he gives no other instruction.

## Stage 1 (2026-10-19 to 2026-10-21)

**D-1. Verdict GO WITH CHANGES, not INCONCLUSIVE.** Three hosts were blocked: Forgejo, Codeberg and Miraheze. Even so, the GitHub copy of BCData and three independent column readings could be read and cross-checked. Neither NO-GO condition holds (see STAGE1_REPORT).

**D-2 (for Andrew). How to get current-version data.** Forgejo robots.txt appears to disallow raw files, archives, release downloads and the API for all user agents. This is a lead read through a summarizing tool. Default:
- Stage 2 builds against the GitHub copy (EN, KR and TW at 14.7.0; JP at 15.0.0) and labels it stale.
- The live Forgejo fetch is written but ships disabled (`workflow_dispatch` only, no schedule).
- It is enabled only after (a) a human reads robots.txt and (b) fieryhenry agrees, or names a preferred method such as `git clone`.
- No route around robots.txt is used.

**D-3 (for Andrew). Publishing derived tables when no upstream licence exists.** No licence was found for BCData or BCU. The facts belong to PONOS. Recommended default:
- Publish only derived factual tables: names and numbers, with sources and statuses.
- Never publish raw files or descriptions.
- Credit BCData. Keep the takedown statement.
- Tell fieryhenry before the first public release.
- Until Andrew says yes, Stage 2 builds releases only as local dry-run artifacts.

**D-4 (spec default, for Andrew to confirm). No unmapped raw numeric columns.** Columns with `unknown` status appear in the registry by index only, never in clean tables.

**D-5. Column sources.**
- The registry cites BCU (S2, no licence, read only) and nyanko `data/` (S2, Apache-2.0) for column meanings.
- The battlecatsinfo TSVs (MIT) serve as an independent numeric check.
- No code from any of them is copied.
- Their agreement makes a column `cross-checked` in docs.
- The registry status `confirmed` still waits for the spec's 10-unit and 10-enemy wiki sample check by a human.

**D-6 (for Andrew). `unit_id` = raw file number minus 1**, so `unit001.csv` is unit_id 0. This matches battlecatsinfo and the BCU internal index (S1/S2 agreement on 2,063 of 2,071 forms with this mapping). bcplanner uses 1-based keys, so the README will say plainly that we are 0-based. `enemy_id` = row index after the 2 header lines of `t_unit.csv`, per BCU and nyanko.

**D-7. Scope change: no attack frequency in v1.**
- It needs animation lengths, which BCData DataLocal does not contain.
- v1 publishes `foreswing_frames` and `time_between_attacks_frames`. Both are cross-checked.
- Attack frequency stays UNKNOWN (OQ-4).
- The core "attack timing" requirement in the NO-GO list is met by these two columns.

**D-8. Scope change: cost column.** It is published as `cost_eoc1_raw`, with a caveat that the cost shown in game varies by chapter (OQ-3). Nothing is called plain "cost" until a wiki check confirms it.

**D-9 (for Andrew). Name.**
- No collision was found for `bc-dataset`, `bc-tables` or `bc-opendata`. The checks were partial because GitHub search is unavailable here.
- `bc-dataset` is close to the upstream name "BCData", which could confuse players.
- Default: keep `bc-dataset` and put "interpreted tables, not raw files; see BCData for raw files" in the first README lines.
- Alternative: `bc-tables`.

**D-10 (for Andrew). Relationship to battlecatsinfo.**
- battlecatsinfo already publishes interpreted unit, enemy and stage TSVs for JP and TW under MIT, and it is maintained.
- Default: still build bc-dataset, narrowed to what battlecatsinfo lacks:
  - a documented column registry with sources and status
  - EN and KR coverage
  - per-version release assets with hashes and provenance
  - CSV and Parquet output
- Credit battlecatsinfo, and contact its maintainers before launch.
- Alternative: contribute a data dictionary and export to battlecatsinfo instead.

**D-11. Secondary tables.**
- `unit_form_abilities`, `stages` and `stage_spawns` stay in v1 only for columns that BCU and nyanko both map, with a passing wiki sample.
- Otherwise they are deferred, as the spec allows (ship fewer tables).
- `stage_spawns` is the most likely to slip (OQ-7, OQ-8).

**D-12. Inputs from siblings.** None, as the spec states. There are no differences to log.

## Inherited from bc-template

Made while building the template, 2026-10-19 to 2026-10-21.

1. Lockfile tool: uv (0.11.32 was installed), not pip-tools. uv.lock pins every package with hashes and `uv run --frozen` uses it as is. CI installs the same uv version.
2. Resolution cut-off: `exclude-newer = "2026-10-05T00:00:00Z"` in pyproject.toml, about two weeks before the lock was made, so no package released in the last two weeks is used. This picked Pillow 12.3.0, not 13.0.0 (released 2026-10-16).
3. Template packages live in dependency groups (`tools`, `dev`), not in `[project] dependencies`, so a tool installed with pip from a git tag does not pull in Pillow or pytest.
4. Font: Pillow's embedded Aileron Regular through `ImageFont.load_default(size=...)` instead of a vendored font file. Licence CC0 1.0, recorded in NOTICE as single-source. It covers printable ASCII only, so the preview tool refuses other characters.
5. The social preview check compares decoded pixels, not PNG bytes, because PNG compression can differ between builds of zlib while the pixels do not.
6. The committed social preview sits at `.github/social-preview.png`, the one image path ship-check allows.
7. `make claims` writes claim markers and then lints numbers; `make verify` runs the claims check only. Markers inside code spans and code blocks are documentation, not markers. docs/inputs/ is not scanned by the claims or examples tools, because it holds copies of other repos' docs.
8. `--lint-numbers` also skips console example blocks (their output is checked by `make examples`) and docs/DATA_DICTIONARY.md (generated from schemas). Dates such as 2026-10-19 are reported, since a date is a claim too.
9. caveats.txt sits at the repo root. A caveat marker found in the docs but not listed there is a warning, not a failure.
10. Console examples: `exit=N` applies to the last command of a block; earlier commands must exit 0. stdout and stderr are compared together. The runner also enforces the "do not modify tracked files" rule by comparing `git diff` before and after.
11. Schema validation requires every schema to declare Draft 2020-12 and a `schema_version` property, and YAML timestamps are read as strings so YAML and JSON behave the same. A MAP.yml pattern that matches no files is a warning, so empty-but-valid outputs do not fail.
12. The data dictionary also requires a top-level `title` and `description` on each schema, and walks nested objects, array items, `$defs`, `anyOf` and `oneOf`.
13. stable_json writes two-space indented JSON with `", "` and `": "` separators (compact separators for JSONL), floats in Python's shortest round-trip form, -0.0 as 0.0, and refuses NaN and Infinity.
14. polite_http retries only network errors and HTTP 5xx; any other 4xx fails at once without retry, and 403 and 429 raise StopFetching. The duplicate-URL guard counts a URL as fetched even when the fetch fails, so a caller cannot loop on it.
15. gh_issue uses the REST API through urllib, not the `gh` CLI, so it needs nothing but Python and GITHUB_TOKEN. It lists issues with `state=all` and ignores labels when searching, so removing a label never causes a duplicate. A closed issue with the same key is reopened rather than duplicated. It sends `Accept: application/vnd.github+json` and no API version header, so the API default version applies.
16. gh_issue tests use hand-written issue lists (`SYNTHETIC_issues.json`) in the shape of the REST API response, not recorded responses: the GitHub REST API answered HTTP 403 from this sandbox for repositories not attached to the session.
17. site_offline_check flags every absolute URL string in JavaScript, not only those passed to fetch and similar calls, because a string can reach `img.src` or similar. Namespace URIs go in the allow-list. `<link>` tags whose rel is only canonical, alternate, author, license or me are not loads and are allowed.
18. Keepalive measures the committer date of the newest commit, commits only when it is strictly more than 45 days old, and the workflow pushes. It commits as `github-actions[bot]` with the address shown in the actions/checkout README at the pinned commit.
19. ship-check allows two commit author addresses: Andrew's noreply address from CLAUDE.md and the GitHub Actions bot address, because the keepalive and "commit only when output changed" pipelines commit as the bot. This is wider than "only the noreply address in CLAUDE.md"; tools/ship_check.toml is the one place to narrow it.
20. ship-check limits: data files up to 256 KB outside folders named fixtures, samples or data (any depth). Its files are tracked files plus untracked files that are not ignored. It fails outside a git checkout, since commit authors cannot be checked there. It also checks that CITATION.cff matches project.json, so a renamed repo cannot keep the template's citation.
21. Demo files outside `template_demo/` (one schema, one claim producer, one doc page) all carry template_demo in their names, so ship-check catches any that M1 forgets.
22. Every listed doc in docs/ starts as a skeleton, including TAKEDOWN.md, which already holds real text and only needs review. Exceptions: docs/DATA_DICTIONARY.md is generated and has no marker, and docs/PROGRESS.md has the marker on its second line because CLAUDE.md section 0 requires its first line to be `Status: ...`.
23. CI does not use actions/setup-node. `make test` runs `node --test` when node is on PATH, skips it with a note when node is missing and no JavaScript tests exist, and fails when JavaScript tests exist without node.
24. The keepalive workflow pushes to `GITHUB_REF`, which for a scheduled run is the default branch per the GitHub docs. The schedule event has no webhook payload, so `github.event.repository` is not used.
25. The issue form's region dropdown lists only the suite's region codes (en, jp, kr, tw) and "not sure", without naming countries, so it states no game fact.
26. The two tests that run ship-check on a copy of the real template (fails untouched, passes once finished) run only while TEMPLATE_README.md exists, that is, only in bc-template. In a tool repo they skip, so placeholder or skeleton rules do not fail `make verify` in the middle of Stage 2; the repo meets ship-check for real at M4. The start-a-repo commands in TEMPLATE_README.md were tested end to end on 2026-10-21 in a scratch folder: `make verify` passed in the new repo, with these two tests skipped.
