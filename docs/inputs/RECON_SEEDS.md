# Recon seeds: leads to verify in Stage 1 (hypotheses, not facts)

Source and limits. Compiled on 18 Oct 2026 from the 17 Oct research report plus one round of web searches. Nothing below was read from the repositories themselves: GitHub's API was not reachable from the session that compiled this, and page fetches were not approved. Titles and URLs are exactly what search results showed. Every other statement is a hypothesis. Stage 1 must read the sources and record what it finds in docs/RECON.md. If a lead is wrong, say so in RECON.md and move on.

## Existing projects that may overlap with a tool in this suite

| Lead | URL | Relevant to | What Stage 1 must check |
|---|---|---|---|
| piggecutlet/battlecats-events | https://github.com/piggecutlet/battlecats-events | bc-events | What it outputs (ICS, JSON, history?), which regions, whether it is maintained, licence. Does it already do what bc-events plans? |
| bctggbcxghbn-blip/game-event-calendar | https://github.com/bctggbcxghbn-blip/game-event-calendar | bc-events | The title is generic. Check whether it is about Battle Cats at all. |
| thasmin/bcplanner ("Battle Cats Planner") | https://github.com/thasmin/bcplanner | bc-events, bc-checklist | What it plans, whether it is maintained, whether it tracks ownership or events. |
| GeckMan/Battle-Cats-Progress-Tracker | https://github.com/GeckMan/Battle-Cats-Progress-Tracker | bc-checklist | Is it local-first and offline, multi-profile, exportable, maintained? Is bc-checklist still worth building? |
| nicholas-c-git/battle-cats-ml | https://github.com/nicholas-c-git/battle-cats-ml | bc-dataset, bc-calc, bc-counters | The title suggests machine learning. Does it publish unit or stage data, or formulas, and under what licence? |
| Battle-Cats GitHub organization | https://github.com/Battle-Cats | any | What it hosts and whether it overlaps with any tool here. |
| twkim96/catsroll | https://github.com/twkim96/catsroll | outside the suite | Gacha tooling. Note only. |

## Sources the research said exist (confirm by reading them)

| Lead | URL | Relevant to | Note |
|---|---|---|---|
| fieryhenry/bcedd | https://codeberg.org/fieryhenry/bcedd | bc-events | Search title: "A tool for downloading Battle Cats event data". README not read. Find the URL patterns, whether any key is needed, and whether it works for 15.x. |
| fieryhenry/tbcml | https://github.com/fieryhenry/tbcml | bc-events | Search title says to see the Codeberg repo instead. Confirms the move; contents not read. |
| fieryhenry/BCSFE-Python | https://github.com/fieryhenry/BCSFE-Python | context | Search title says it mirrors Codeberg and asks for issues there. |
| godfat/battle-cats-rolls, commit "Update BCJP event data" | https://gitlab.com/godfat/battle-cats-rolls/-/commit/3a1378f721786c8d3005c1f30c5dc22ea02d912f | bc-events | A commit with that title suggests dated event data lives in the git history. Find which files hold it, how far back it goes, and what licence or terms cover the data. This is the lead for a historical backfill. |
| BCData (Forgejo, Codeberg, archived GitHub copy) | see the spec | bc-dataset, bc-changes, bc-checklist | Licence unknown. Layout and version-to-commit mapping unverified. |
| Battle Cats Ultimate source | https://github.com/battlecatsultimate | bc-calc, bc-dataset | Licence unknown. Read for understanding only. |

## Do not use

- fieryhenry/battlecats (https://github.com/fieryhenry/battlecats). The search title describes it as a decompilation of the game. Do not read or reproduce it, and do not use it as a source. See CLAUDE.md section 3.
- UADreadnoughtDunker/UnfairAdvantage-BattleCats and other save editors. They sit in the lane this suite avoids.

## Name checks

A web search (not GitHub's own repository search) for bc-dataset and bc-calc with Battle Cats terms returned only an unrelated POSIX bc calculator. Searches for bc-events, bc-changes, bc-checklist and bc-counters returned no exact-name match. That is weak evidence. Stage 1 must search GitHub directly by name and by description, and report.

## Carried from the 17 Oct research and still unverified

- Event files named gatya, sale and item exist for en, jp, kr and tw, and are downloadable without a key.
- BCData receives a commit per release on Forgejo, with messages in the style "jp 15.6.0 data".
- Versions: global 15.6, Japan 15.7. The Miraheze wiki is the canonical reference.
- godfat's Battle Cats Rolls has an owned-cats code (a radix-62 bitmask).
- No licence was found for BCData, bcedd, tbcml, BCSFE-Python or Battle Cats Ultimate.
