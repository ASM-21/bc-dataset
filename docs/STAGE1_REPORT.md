# Stage 1 report: bc-dataset

Date: 2026-10-21. Recon only; no product code was written. Details are in docs/RECON.md, docs/OPEN_QUESTIONS.md and docs/DECISIONS.md.

## Verdict: GO WITH CHANGES

Neither NO-GO condition holds:
1. **Decrypted data can be retrieved.** The GitHub copy of BCData (https://github.com/fieryhenry/BCData, `ce139aac`) holds all four regions: EN, KR and TW at 14.7.0 (Oct 2025) and JP at 15.0.0 (Nov 2025). This copy is stale; it is about a year behind the JP 15.7.1 that battlecatsinfo reports. The live Forgejo copy could not be read from this sandbox.
2. **The core columns reach better than `single-source`.**
   - Cat forms: HP, attack, attack timing (foreswing and time between attacks), cost (raw), range and speed.
   - Enemies: HP, attack and range.
   - All of these are mapped the same way by BCU (S2) and nyanko (S2, Apache-2.0).
   - Their values match battlecatsinfo's independent MIT tables on 99.6% to 100% of 2,071 cat forms and 750 enemies.

Two GO WITH CHANGES triggers apply:
- **An existing project already publishes part of the scope.** battlecatsinfo (MIT, maintained) publishes interpreted JP and TW unit, enemy and stage tables.
- **Some fields cannot be sourced.** Attack frequency needs animation lengths that BCData does not include. `stage_spawns` has quirks that are not yet cross-checked.

Blocked hosts:
- git.battlecatsmodding.org (shell)
- codeberg.org
- battlecats.miraheze.org
- battle-cats.fandom.com (shell)
- repos.ecosyste.ms (shell)
- api.github.com search and github.com web pages

## Evidence table

| Upstream fact | Source | Result | Status |
|---|---|---|---|
| BCData GitHub copy exists, layout `<ver><region>/{DataLocal,resLocal}`, latest-only at HEAD | git clone of fieryhenry/BCData at `ce139aac`; `latest.txt` | ok | single-source (S1) |
| Mirror versions: en/kr/tw 14.7.0 (`f5303ad5`, 2025-10-21), jp 15.0.0 (`17c39358`, 2025-11-06) | git history | ok, stale | single-source (S1) |
| BCData moved to Forgejo; GitHub copy no longer used | mirror README at `ce139aac` | ok | single-source (S1) |
| Forgejo layout `game_data/<lang>/<ver>/`, tags and releases, update about 2026-09-22 | WebFetch lead; bcplanner README `128e2b2a` | shell blocked | unverified |
| BCData licence | all mirror history; Forgejo page (lead) | none found | single-source |
| Forgejo robots.txt disallows raw, archive, release and API paths | WebFetch lead | text not seen verbatim | unverified |
| unit file `unitNNN.csv`: hp 0, kb 1, speed 2, atk 3, tba 4 (x2 frames), range 5, cost-raw 6, recharge 7 (x2 frames), foreswing 13 | BCU `DataUnit.java` @`8920447e`; nyanko `unitid.rs` @`9597acbc`; battlecatsinfo `catstat.tsv` @`4baf8c1b` | 99.6% to 99.9% agreement across 2,071 forms | cross-checked |
| `t_unit.csv`: 2 header lines, row = enemy_id; hp 0, kb 1, speed 2, atk 3, tba 4 (x2), range 5, money 6, foreswing 12 | BCU `PackData.java`, `DataEnemy.java`; nyanko `t_unit.rs`; battlecatsinfo `enemy.tsv` | 100% across 750 enemies | cross-checked |
| 30 frames per second | BCU `MainBCU.toSeconds`; nyanko `Entity` doc | agree | cross-checked |
| Displayed cost = raw x chapter multiplier | BCU `Form.getDefaultPrice` and `EForm.getPrice`; nyanko field doc | formula form agrees; in-game value not checked | single-source per formula (OQ-3) |
| Attack frequency needs animation length | BCU `DefaultData.getItv`; nyanko `Entity::attack_cycle` | no `.maanim` in BCData | cross-checked (that it is not derivable from DataLocal) |
| Raw row count is not the form count | mirror files compared with battlecatsinfo | 792 of 830 files have 3 rows | single-source (OQ-5) |
| unit_id = file number minus 1 | battlecatsinfo id 0 = `unit001.csv` (Cat); cross-check alignment | ok | cross-checked |
| Names: `Unit_Explanation<N>_<lang>.csv` field 1, `Enemyname.tsv` | mirror tree; BCU MultiLangCont use | ok | single-source |
| Stage spawn line layout | BCU `Stage.java` lines 213-250 | heuristics present | single-source |
| JP 15.7.1, TW 15.5 | battlecatsinfo `data/config.json` | ok | single-source |
| EN 15.6 | none | not found | unverified |
| Fandom stale after 13.6 | WebFetch lead | page text says so | unverified (lead) |
| Miraheze wiki is canonical; its licence | WebSearch shows the pages exist | could not read | unverified |

## What failed or is unverified

- **Forgejo.** Tags, version mapping, `metadata.json` and current EN/KR versions could not be read (blocked; robots refused WebFetch).
- **Codeberg.** BCData mirror and bccsv were not read.
- **Miraheze wiki.** No page could be opened, so no S3 citation exists yet. All wiki sample checks become human tasks.
- **Cross-check version gap.** The cross-check compares EN 14.7.0 with JP 15.7.1, so the few mismatches are unexplained (OQ-11).
- **Form count and stage IDs** are UNKNOWN (OQ-5, OQ-7).
- **Name collision search.** GitHub search is unavailable, so only partial checks ran (below).

## Proposed scope changes

1. Drop attack frequency from v1. Publish `foreswing_frames` and `time_between_attacks_frames` (D-7).
2. Publish the cost column as `cost_eoc1_raw`, with a caveat, until a wiki check (D-8).
3. Narrow the pitch next to battlecatsinfo. Offer documented, sourced, multi-region (EN/KR included), versioned CSV and Parquet releases with a column registry, and credit battlecatsinfo (D-10).
4. Keep `unit_form_abilities`, `stages` and `stage_spawns` only where BCU and nyanko agree and a wiki sample passes. Otherwise defer, with `stage_spawns` first to go (D-11).
5. First build from the stale GitHub copy. The live Forgejo fetch ships disabled pending D-2.

## Licence and terms findings

- **BCData** (GitHub and Forgejo): no licence found. **BCU** (both repos): no licence found. Read only; nothing copied.
- **nyanko** `data/` crate: Apache-2.0. The parent app is PolyForm Noncommercial. Cite the crate only.
- **battlecatsinfo**: MIT. **bcplanner**: no licence found. **bccsv**: GPLv3 (lead).
- **Forgejo robots.txt** (lead): disallows raw, archive, release-download and API paths for all agents. A scheduled bot pull would conflict with it. This is a terms signal, so no automated fetch until D-2 is resolved.
- **Game facts** belong to PONOS. The plan is names and numbers only, with a takedown notice.

## Name collision result

No repo named `bc-dataset`, `bc-tables` or `bc-opendata` was found. The checks were partial:
- `git ls-remote` for ASM-21
- WebSearch with three queries
- the ecosyste.ms `battle-cats` topic page (21 repos)

GitHub repository search itself could not be run here. One risk is that "bc-dataset" reads close to the upstream "BCData".

## Decisions I need from Andrew

1. **Forgejo access (D-2).** Default: build from the GitHub copy, ship the live fetch disabled, and ask fieryhenry before enabling it.
2. **Publishing without an upstream licence (D-3).** Default: yes, derived names and numbers only, with credit and takedown, after telling fieryhenry. Releases stay dry-run until you confirm.
3. **Unmapped columns (D-4).** Default: never publish them.
4. **battlecatsinfo overlap (D-10).** Default: build bc-dataset narrowed to registry, EN/KR, releases and provenance, and credit battlecatsinfo.
5. **ID base (D-6).** Default: 0-based `unit_id` (file number minus 1).
6. **Name (D-9).** Default: keep `bc-dataset`. Alternative: `bc-tables`.

## Stage 2 estimate

- **M1 contracts** (schemas, registry format, ID_SCHEME, harness): 1 session.
- **M2 core**:
  - units, unit_forms, unit_form_stats, enemies, enemy_stats and names from the mirror: 1 to 2 sessions
  - abilities, stages and spawns: 1 more, or deferred
- **M3 delivery** (build and release workflows in dry-run, LATEST.json, `bcds.py`): 1 session.
- **M4 docs and handoff**: 1 session.

Expect 4 to 6 sessions. The real first run, and every wiki sample check, are human tasks after that.
