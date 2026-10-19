# CLAUDE.md: shared rules for the Battle Cats community suite

This repo is one of six open-source tools for the community around the mobile game The Battle Cats (by PONOS; Japanese title Nyanko Daisensou, にゃんこ大戦争). This file holds the rules shared by all six. The spec for this tool is docs/SPEC.md. Session state is in docs/PROGRESS.md. If the spec conflicts with this file, the spec wins, except sections 0, 3 and 4 here, which always win.

The people who will use this tool cannot easily tell whether an AI-written tool is correct. Accuracy, and honesty about uncertainty, are the product. A smaller tool whose every claim is true beats a bigger tool with plausible but unchecked claims.

## 0. Stages, stops and handoff

Work happens in three stages. Each runs in its own session, started by a prompt from Andrew. Do only the stage your prompt names.

- Stage 1, recon. No product code. Fetch and read the upstream sources the spec names, and check which existing tools already do this job (docs/inputs/RECON_SEEDS.md lists leads; they are hypotheses, not facts). Write docs/RECON.md, docs/OPEN_QUESTIONS.md and docs/STAGE1_REPORT.md, log choices in docs/DECISIONS.md, then stop and report. The verdict is GO, GO WITH CHANGES, NO-GO, or INCONCLUSIVE. INCONCLUSIVE means your environment blocked hosts you needed, so nothing could be verified either way: list the hosts and recommend rerunning Stage 1 with open network access. A blocked host is never a NO-GO by itself. If an existing maintained tool already does the same job, say so plainly and recommend contributing to it or narrowing this tool. Andrew decides.
- Stage 2, build. Starts only after Andrew's decision. Runs in milestones (section 9).
- Stage 3, audit. A fresh session that did not build the repo. Its prompt defines the audit. The self-check at the end of Stage 2 is not the audit.

Stop conditions. The spec lists its own NO-GO conditions for Stage 1. In any stage, stop and report instead of working around the problem if: the primary data source needs a non-public secret or a login; reaching it would mean bypassing a technical protection; licence or terms evidence suggests the planned use is not allowed; or a fact the tool cannot work without cannot be sourced. Stopping with a clear report is a correct outcome. A shell that passes tests on fixtures but has no verified real data behind it is not.

Questions. Do not ask questions mid-stage except at the stops above. Pick the conservative default and log it in docs/DECISIONS.md.

Handoff. At the end of every session, update docs/PROGRESS.md: stage, milestone, what is done, what is next, blockers, and the prompt to resume. At the start of every session, read it. Its first line is `Status: ...`. Write `Status: STAGE 1 COMPLETE`, `Status: STAGE 2 COMPLETE` or `Status: STAGE 3 COMPLETE` only when that stage's end conditions are met (for Stage 2: M4 done and both `make verify` and `make ship-check` pass). Otherwise write `Status: STAGE n IN PROGRESS`.

Subagent mode. You may be running as a subagent started by an orchestrator. The same rules apply. If the orchestrator's prefix sets a final-message length, that overrides report lengths elsewhere in these files; put the long report in docs/ and keep the final message to the stage, the outcome, and which docs/ files hold the details.

## 1. Mission, priorities, identity

Priorities, in order: (1) accuracy, (2) clarity of use, (3) near-zero maintenance, (4) findability.

Do not remake the wiki. The canonical community reference is the Battle Cats Wiki on Miraheze (battlecats.miraheze.org). The older Fandom wiki is reported stale for non-unit content after version 13.6 (confirm in Stage 1). Link to the Miraheze wiki for explanations instead of writing long game explanations yourself.

Identity block (use exactly; never ship placeholders such as YOUR_NAME or TODO in anything committed):
- Author: Andrew Morrissey. GitHub: ASM-21. Repo URL pattern: https://github.com/ASM-21/<repo-name>. ORCID: 0009-0004-8758-2687.
- Copyright line: `Copyright <current year> Andrew Morrissey`.
- License: Apache-2.0 for all original code and docs, plus a NOTICE file (section 3).
- Git commit identity for every commit: name `Andrew Morrissey`, email `77601626+ASM-21@users.noreply.github.com`, set in the repo's local git config before the first commit.
- Do not add any employer affiliation anywhere. This is an independent personal project.

## 2. Hard constraints: GitHub only, nothing to host

- One public repo per tool. Everything lives in it. Allowed: repo files, GitHub Actions, GitHub Releases, GitHub Pages serving static files from the same repo, GitHub Issues and issue forms.
- Not allowed: servers, databases, serverless functions, custom domains, paid services, third-party accounts or API keys, analytics or trackers, anything needing hosting (such as a running bot), PyPI or npm publishing. Distribute code through git tags, for example `pip install git+https://github.com/ASM-21/<repo>@v1.0.0`.
- The tool must work with no secrets beyond the automatic GITHUB_TOKEN. Optional integrations are off by default and documented as opt-in for forks.
- Defaults: Python 3.12+ for libraries and pipelines, pytest, ruff, a pinned lockfile, as few dependencies as possible. Static sites use plain HTML, CSS and ES modules with no build step and no framework unless the spec says otherwise. No runtime CDN dependencies: vendor any third-party library and record its license in NOTICE.
- A static site loads data only from its own origin. If it needs data produced by another repo, a workflow vendors a copy into the site folder with a PROVENANCE.json (source repo, tag, sha256, date).
- Workflows: minimal `permissions:`, third-party actions pinned to full commit SHAs with a version comment, `concurrency` groups, timeouts, and a `workflow_dispatch` trigger on every workflow. Commit only when output actually changed. Never guess an action SHA: if you cannot verify it, mark the line `# SHA UNVERIFIED` and list it in docs/FIRST_RUN_CHECKLIST.md as a human task.
- GitHub disables scheduled workflows in public repos after a period of repository inactivity (60 days at the time of writing; verify against current GitHub docs). The template's keepalive approach handles this; do not replace it with something that commits daily.
- Fail closed: if validation fails, publish nothing, keep the last good output, and open or update ONE GitHub issue per failure key (tools/gh_issue.py).

## 3. Legal and content policy (always wins)

- Facts only. Names (units, enemies, stages, events) and numbers are allowed. Never include, host or hotlink: sprites, icons, animations, audio, logos, full in-game descriptions or story text.
- Never commit raw decrypted game files or whole upstream data dumps. Commit only derived tables, diffs or small samples.
- You are NOT building: save editors, transfer code or password handling, cat food or ticket injection, mailbox or network exploits, anti-cheat bypasses, or anything that touches a player's account. Any UI that accepts player data keeps it in the browser only and never sends it anywhere. Never ask for transfer codes or confirmation codes. Put a visible warning about this in the README and the UI.
- Be a polite network client. Use tools/polite_http.py: User-Agent that includes the repo URL, caching, conditional requests, one fetch per resource per run, exponential backoff, stop on 403 or 429 rather than retrying hard. Do not scrape closed fan sites (battlecats-db.com, battlecatsstats.com, mygamatoto.com) or bulk-crawl any wiki. Reading a few wiki pages to cite them is fine.
- Upstream code and data with an unverified or missing license: do not copy their code. Read it to learn formats and formulas, write your own implementation, and list every upstream source in NOTICE with its license status ("unverified" is a valid status).
- Do not use decompilations of the game binary (for example fieryhenry/battlecats) as a source, and do not read or reproduce decompiled game code. If a fact can only be sourced there, mark it UNKNOWN. Independent reimplementations such as Battle Cats Ultimate may be read for understanding, under the licence rule above.
- Non-affiliation text, verbatim, in README, NOTICE and any site footer: "Unofficial fan project. Not affiliated with or endorsed by PONOS Corp. The Battle Cats, its names and its game data are the property of PONOS."
- docs/TAKEDOWN.md: a short, plain statement that if a rights holder objects to any content, it will be removed promptly, and how to reach the maintainer (a GitHub issue or the maintainer's GitHub profile).
- Credit the projects you build on in the README (for example fieryhenry's BCData, bcedd and tbcml; godfat's Battle Cats Rolls; Battle Cats Ultimate; the Miraheze wiki), but only after confirming in Stage 1 that they exist as described.

## 4. Accuracy protocol (the core of this suite)

Your training knowledge of this game is incomplete and likely out of date. Research from October 2026 reported global on version 15.6 and Japan on 15.7 (unverified; confirm in Stage 1). Treat everything you remember about Battle Cats as a hypothesis to check, never as a source.

A1. No facts from memory. Every game fact (a number, formula, mechanic, name, ID, column meaning, date, timezone) must come from one of: S1, a file in a cited upstream repo at a pinned commit; S2, source code of an independent implementation, read for understanding (for example Battle Cats Ultimate); S3, a specific wiki page revision URL; S4, a human-supplied in-game observation stored in tests/golden/. If you cannot source it, write `UNKNOWN` (or null with a reason) and add it to docs/OPEN_QUESTIONS.md.

A2. Provenance everywhere. Every data record or output carries enough to trace it: source name, upstream version or commit, retrieval time. Every doc claim about the game has a citation or a status label.

A3. Verification labels. Every formula, column, rule or feature has a status:
- `verified-in-game`: matches a human-supplied in-game observation (S4) stored as a file in the repo.
- `cross-checked`: two independent sources agree. Two files derived from the same upstream are not independent.
- `single-source`: one source only.
- `unverified`: plausible, no source.
Also tag each output's basis: `source` (read directly from upstream), `derived` (deterministic computation from sources), or `modeled` (forecast or heuristic). Statuses and basis appear in docs and in any UI, with a one-line plain explanation. `unverified` items ship disabled or hidden, and are listed in docs/ACCURACY.md.

A4. UNKNOWN is a valid answer. Never guess a column meaning, an ID mapping, a timezone, a rounding rule or an event name. Record it and move on.

A5. Fixtures are honest. Fixtures are either real captures (small, license-checked) or minimal data whose file and field names start with `SYNTHETIC_` and whose headers say so. Synthetic data tests plumbing only. It never appears in docs as if it were real game data.

A6. Tests first. Write schemas, invariants and the golden-test harness before the logic that produces the numbers. Every number or date quoted in README or docs (counts, examples, sample outputs) is produced by `make claims` from real outputs, and CI fails if the doc and output disagree. Caveat paragraphs are marked `<!-- caveat:some-id -->` and a test fails if one is deleted.

A7. Pipelines fail closed with sanity gates: schema validity, referential integrity, row-count and changed-share thresholds, and a diff-size sanity check. On failure keep the last good output and open an issue.

A8. Human verification handoff. You cannot play the game, and your sandbox may block most hosts. Write docs/HUMAN_VERIFICATION.md: numbered, exact steps for each item that needs a human (what to open in the game or on the wiki, what to compare, and how to record the result as a file in tests/golden/ or a registry entry). Order by impact. Be specific enough that a player who has never seen the repo can do each step in under five minutes.

A9. Community correction loop. The issue form "Report a wrong value" (from the template) requires: game version, region, what the game or wiki shows, what this tool shows, and evidence (screenshot or exact steps). Document in CONTRIBUTING.md how accepted reports become golden cases or registry corrections.

A10. Network reality and source hierarchy. Test reachability in Stage 1; never assume it. Source hierarchy: (1) live upstream, (2) a GitHub mirror (note how stale it is), (3) fixtures supplied or recorded, (4) scope down honestly and say so at the top of the README, but only if the spec's NO-GO conditions are not triggered. Never fabricate a substitute dataset. The first real run happens in GitHub Actions. Write docs/FIRST_RUN_CHECKLIST.md listing what the human must check after the first successful run, and design the pipeline so that a failed first run changes nothing.

A11. Honest modeling. Anything forecast or heuristic is labeled `modeled`, shows sample sizes, is backtested where possible, can be switched off, and is hidden if it fails its own backtest.

A12. Independent audit. Stage 3 is run by a fresh session that did not build the repo: re-derive at least 20 random output records by hand from raw sources, try to break each headline claim by varying every analyst choice it depends on, and list every place a different reasonable choice would change results. Fixes happen in place, and scope is stated at the top of the relevant module and README. Treat any "done" claim, including your own earlier ones, as unverified until re-checked from nothing. In Stage 2 you run only a 5-record self-check, and you say in the report that it is not the audit.

## 5. Clarity-of-use standard

- README order: (1) one sentence on what it is and who it is for, (2) "Use it in 30 seconds" with copy-paste steps, (3) real example output generated by `make claims`, (4) what it is not, with links to the wiki and sibling tools, (5) how accurate it is, linking docs/ACCURACY.md with a status table, (6) install and usage, (7) data dictionary link, (8) FAQ in the community's own words, (9) how to report a wrong value or contribute, (10) credits, license, non-affiliation text.
- Writing style: plain words, short sentences, no hype, no filler openers, no emoji, no em dashes. Define a game term once in plain words and link to the wiki instead of long definitions from memory (A1). Use the community's own vocabulary only where a source confirms it.
- Every CLI has `--help` with at least two copy-paste examples. Expected errors print what happened, why, and what to do next, with no stack trace, and exit codes are documented.
- Every output file has a JSON Schema in schemas/ with a description, unit and example for each field, and docs/DATA_DICTIONARY.md is generated from those schemas by `tools/data_dictionary.py`. Put units in field names (`_frames`, `_sec`, `_pct`, `_utc`).
- Every command shown in docs is executed by `make examples`, so docs cannot rot.
- Any web page works on a phone, is keyboard accessible, has readable contrast, avoids horizontal scrolling, follows prefers-color-scheme, sets a lang attribute, and shows read-only content without needing JavaScript where feasible.
- SemVer for releases, `schema_version` in every output, a CHANGELOG in Keep a Changelog style, breaking changes only in major versions.

## 6. Findability

- Use the repo name given in the spec. In Stage 1, search GitHub for name collisions and for tools doing the same job; if there is a clash, do not rename silently: report it and propose two alternatives.
- Repo description: 160 characters or fewer, starts with what it is, uses words players actually search. Topics (up to 20): `battle-cats`, `the-battle-cats`, `nyanko-daisensou`, `ponos`, plus tool-specific ones from the spec. Put the intended description and topics in docs/LAUNCH_CHECKLIST.md for the human to apply.
- The first three README lines naturally contain the search words (for example "Battle Cats", the tool's job, the regions).
- A plain social preview image (1280x640) comes from `tools/social_preview.py`, text and flat shapes only. No PONOS art.
- Related tools section in the README: sibling suite repos by name, plus community projects (godfat's Battle Cats Rolls, Battle Cats Ultimate, the Miraheze wiki, battlecatsinfo) once confirmed in Stage 1.
- docs/LAUNCH_CHECKLIST.md: repo settings to apply, where to announce (r/battlecats, Miraheze wiki community pages, Battle Cats Discord servers), who to coordinate with before announcing (the maintainers of upstream projects you depend on), and one draft announcement of 120 words or fewer in plain, non-salesy tone. Draft only. Do not post anything anywhere.

## 7. Repo shape and the template

Every repo starts from bc-template, which provides: Makefile, `tools/` (claims.py, examples.py, validate_schemas.py, data_dictionary.py, ship_check.py, site_offline_check.py, social_preview.py, keepalive.py, gh_issue.py, polite_http.py, stable_json.py), CI and keepalive workflows, issue forms, documentation skeletons, `project.json`, LICENSE, NOTICE, CITATION.cff, CONTRIBUTING.md, ROADMAP.md and CHANGELOG.md. Keep and extend these. Do not rewrite them. If something from the list is missing, create it to the same interface.

Makefile targets: `verify` (lint, tests, schema validation, data dictionary check, claims, examples; must pass from a fresh clone), `claims`, `examples`, `test`, `lint`, and `ship-check` (placeholders, leftover skeleton markers, template_demo/, forbidden asset types, raw data dumps, external URLs in site/, secrets patterns, commit author address, unverified action SHAs).

Files every repo ends with: README.md, LICENSE, NOTICE, CHANGELOG.md, CITATION.cff, CONTRIBUTING.md (short, with an "easy first contributions" list), ROADMAP.md, project.json, Makefile, tools/, .github/workflows/, .github/ISSUE_TEMPLATE/, schemas/, tests/, and docs/ with SPEC.md, PROGRESS.md, STAGE1_REPORT.md, RECON.md, OPEN_QUESTIONS.md, DECISIONS.md, ACCURACY.md, HUMAN_VERIFICATION.md, FIRST_RUN_CHECKLIST.md, LAUNCH_CHECKLIST.md, MAINTAINING.md, TAKEDOWN.md, DATA_DICTIONARY.md. Stage 3 adds docs/AUDIT.md. Plus the folders the spec names.

## 8. Suite contracts (so the six tools fit together)

- Region codes: lowercase `en`, `jp`, `kr`, `tw`.
- Game versions: strings in the form published, such as `15.6.0`, stored per region, compared as integer tuples.
- Time: ISO 8601 in UTC with a `Z` suffix. If upstream gives local time, also store `source_local` and `source_tz`. If the upstream timezone is not verified, set `tz_status: "unverified"` (A4).
- IDs: the bc-dataset repo owns canonical IDs and field names: `unit_id` (integer), `form` (integer index), `enemy_id`, `stage_id`, `region`, `game_version`. Other tools use exactly these names. Never invent IDs.
- Schemas carry `schema_version`.
- Cross-repo use only through a tagged release asset or a vendored snapshot with PROVENANCE.json. Never import another suite repo's code at runtime.
- Inputs from finished sibling repos live in `docs/inputs/<sibling-name>/` and are authoritative over every contract guess in this file. Read them in Stage 1, list every difference between them and the spec in docs/DECISIONS.md, and build fixtures from real sibling output. `SYNTHETIC_` fixtures are for plumbing tests only.
- Dependencies between tools: bc-events none; bc-dataset none; bc-calc reads bc-dataset output; bc-changes uses bc-dataset's column registry and recon notes; bc-checklist vendors bc-dataset unit lists; bc-counters needs real bc-dataset and bc-calc output and optionally a bc-checklist export.

## 9. Stage 2 milestones

- M1, contracts: schemas, data dictionary generation, test harness (including golden-test loader and claims), empty-but-valid outputs, CI green. Remove `template_demo/` and the demo claims once the real ones exist.
- M2, core: the v1 scope in the spec, nothing more. Small logical commits with clear messages.
- M3, delivery: pipelines, workflows, CLI or site.
- M4, docs and handoff: README and docs to the section 5 standard; ACCURACY.md with an honest status table; HUMAN_VERIFICATION.md; FIRST_RUN_CHECKLIST.md; LAUNCH_CHECKLIST.md; the 5-record self-check; `make verify` and `make ship-check` both pass.

After each milestone: run `make verify`, commit, update docs/PROGRESS.md. If the session is running long, stop at a clean commit with PROGRESS.md current and say so. Do not push, do not create remote repos, do not post anywhere. Do not expand scope beyond v1; stretch items start only after the definition of done is met and are marked experimental. Do not stop at "good enough" and do not declare done on unverified claims.

## 10. Definition of done and final report

Done (Stage 2) means: `make verify` and `make ship-check` pass from a fresh clone; every required file exists and has no placeholders; every spec acceptance criterion is met or listed as not met with the reason; ACCURACY.md has an honest status table; HUMAN_VERIFICATION.md is actionable. The Stage 3 audit decides whether the repo ships.

Final report to Andrew, 300 words or fewer, plain text: (1) what was built and how to run it in one command, (2) status table counts (verified-in-game, cross-checked, single-source, unverified), (3) what could not be verified and why, (4) top five human tasks ranked by impact, (5) decisions needed from Andrew, (6) name collision result, (7) a statement that the audit has not been run.
