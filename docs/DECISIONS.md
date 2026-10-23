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

## Stage 2 (2026-10-21 to 2026-10-22)

**D-13. Andrew's decisions on the Stage 1 report (2026-10-21).** All six recommended defaults are accepted:
1. D-2: build from the BCData GitHub copy; the live Forgejo fetch ships disabled; Andrew asks fieryhenry before it is enabled.
2. D-3: publish derived names and numbers only, with credit and the takedown notice. Releases stay in dry-run mode until Andrew confirms, after he has told fieryhenry.
3. D-4: never publish unmapped columns.
4. D-10: build bc-dataset narrowed to the column registry, EN and KR coverage, versioned releases and provenance; credit battlecatsinfo.
5. D-6: 0-based `unit_id` (file number minus 1).
6. D-9: keep the name bc-dataset.
Also accepted: bc-calc's request for a per-form attack animation length, only if it can be sourced (see D-22).

**D-14. `stages` and `stage_spawns` are deferred.** The `stage_id` composition (OQ-7) and the spawn line quirks (OQ-8) are not settled from two sources. `stage_id` is a suite contract that other tools will join on, so a guessed scheme would be worse than none. The spec allows shipping fewer tables. Listed in ROADMAP.md.

**D-15. Level curve lives in `units`, not `unit_form_stats`.** unitlevel.csv has one row per unit, not per form (BCU and nyanko both key it by unit). Copying it to every form would allow forms of one unit to disagree. It is published as 20 columns `growth_pct_lv001_010` to `growth_pct_lv191_200`.

**D-16. Two status fields per column.** The registry keeps the spec's `status` (confirmed or single-source; confirmed needs the wiki sample check) and adds `verification`, the suite label from CLAUDE.md A3 (cross-checked when two independent sources agree). So a column read the same way by BCU and nyanko and matching battlecatsinfo is `single-source` in status until the wiki check is recorded, and `cross-checked` in verification. Both appear in the data dictionary.

**D-17. Abilities (applies D-11).** An ability is published only when BCU and nyanko read the same raw index the same way. Each ability carries its presence rule and parameter indices in the registry. Not published, because only one source maps them or the meaning differs: cat warp (BCU does not read it for cats), conjure, recharge cut, drain immunity, the multi-band long-distance fields, per-hit ability masks, and target flags at indices 54 (witch) and 76 (eva). Enemy abilities are not a v1 table. No ability has a wiki sample yet, so all are `single-source` in status, like the core columns.

**D-18. Form count rule.** Raw unit files usually have 3 rows whether or not a unit has a true form (Stage 1, OQ-5). Rule (docs/ID_SCHEME.md): rows 0 and 1 are listed when present; row 2 when unitbuy shows true form evidence (index 23 non-zero, 25 or 20 not -1) or the region's name file has a real third name; row 3 likewise with ultra form evidence (24 non-zero or 26 not -1). It agrees with battlecatsinfo's form counts on <!-- claim:formcount-agree-en -->810 of 830<!-- /claim --> EN units. Disagreements are listed in registry/checks/battlecatsinfo_crosscheck.yml; most look like forms added after 14.7.0. It is a derived rule, labelled single-source.

**D-19. Names.** Only each region's main language is used (en, ja, ko, tw files). The extra EN-build languages (de, es, fr, it, th) are left for later. A name is dropped when it is empty, digit-only, a placeholder, the same as the previous form's name, or a shifted description, and invisible variation selectors are removed. The repeated-name rule is stricter than nyanko's: nyanko drops a repeated name only when the descriptions also match, this rule drops it whenever the name equals the previous form's (audit m2; kept by Andrew, D-31).

**D-20. `first_seen_version` comes from this dataset's own build history** (data/state/), not from the game. The history starts at the first build, so every ID in the first build shows that build's version. The column description says so.

**D-21. Rarity is published as `rarity_code` only.** Both sources read index 13 of unitbuy.csv as rarity, but neither gives English names for the codes. battlecatsinfo's units_scheme.json lists six Chinese labels in code order; that list is quoted in docs/ID_SCHEME.md as single-source, and no English label is invented.

**D-22. No attack animation length (bc-calc's request).** The BCData GitHub copy has no .maanim files (checked again in Stage 2: none of the files at ce139aac matches maanim, mamodel or imgcut). battlecatsinfo's catstat.tsv has `backswing` and `attack_frequency` columns, but its extractor is not public, so their method is unsourced. Not published; recorded as OQ-15 and in ROADMAP.md.

**D-23. Release zips are stored without compression.** Deflate output can differ between zlib builds, which would break the promise that the same build gives the same bytes. Parquet files inside are already zstd-compressed by the pinned pyarrow.

**D-24. Regional differences gate.** Regions on the same game version must agree on shared keys, except the entries in registry/regional_differences.yml. The current list holds every difference observed between en, kr and tw 14.7.0 in the mirror (plus caps, form counts from regional names, and unit_id 788). They are listed so the gate can pass, not because they are explained (OQ-17, OQ-18).

**D-25. Gate thresholds.** Row counts may move between 90% and 150% of the previous build; at most 25% of previous rows in units, unit_form_stats and enemy_stats may change. These are first guesses for a game that adds units each version and balances a few; they are in src/bc_dataset/validate.py and may need tuning after real updates (FIRST_RUN_CHECKLIST).

**D-26. Dependencies.** Runtime: pyarrow (Parquet), PyYAML and jsonschema. pandas and DuckDB are in the dev group only, to run the README examples. bcds.py needs only the standard library.

**D-27. Retrieval time of the committed build.** The mirror was cloned in this sandbox at 2026-10-22T00:33:32Z (the clone's .git/HEAD time); that value is in fetch_manifest.json and so in `_versions.retrieved_utc` and PROVENANCE.json.

**D-28. Fixtures are synthetic.** No raw game rows are committed, not even small excerpts, because BCData has no licence and CLAUDE.md section 3 forbids raw files. `make verify` runs on fixtures/SYNTHETIC_bcdata. Real-data checks use the committed derived outputs (samples/, data/state/, LATEST.json, registry/checks/).

## Stage 2 increment (2026-10-23)

**D-29. nyanko does not count as an independent source (Andrew, 2026-10-23; audit finding M3).** Checked again in this increment: nyanko's `data/docs/GRAPHICS.md` line 3 says "`engine.rs` was derived from the game", and `data/src/graphics/tools/crash.rs` line 19 says "Only the states the decompilation settles are reported" (Battle-Cats-Complete at 9597acbc). CLAUDE.md section 3 bars decompilations as a source. So:
- The rule is recorded once, as `verification_rule.independent_sources` in registry/columns.yml: `bcu` and `battlecatsinfo_xcheck`, at least two needed. `registry.load()` refuses any label above what that list allows, and tests/test_registry.py recomputes every label.
- Items whose only second reading was nyanko are now `single-source`. Items that also have battlecatsinfo's value-by-value agreement keep `cross-checked`. Independence note: battlecatsinfo (MIT) publishes tables made by its own extractor, which is not public; its agreement shows the same raw index read with the same scale, independent of BCU's code, but not independent of the raw BCData files that every reader uses. This is the same basis on which Andrew accepted battlecatsinfo for bc-calc on 2026-10-21.
- nyanko stays in NOTICE, RECON and the registry citations as a source read for understanding. Nothing from it decides a label.
- The rule is final; to change it, edit the one list.

**D-30. Form count rule kept (Andrew, 2026-10-23; audit m2).** The evidence-based rule in D-18 and docs/ID_SCHEME.md stays as it is.

**D-31. Duplicate form names kept (Andrew, 2026-10-23; audit m2).** The stricter rule stays: a form name equal to the previous form's name is left blank. docs/ID_SCHEME.md, D-19 and the `rawio.form_names` docstring now say that this is stricter than nyanko's rule, which drops a repeated name only when the descriptions also match.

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
