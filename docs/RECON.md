# RECON: bc-dataset, Stage 1

Recon run by a Claude Code subagent in a cloud sandbox behind an egress proxy. Network checks are dated in UTC: the first batch ran on 2026-10-19 and the rest on 2026-10-21, after a usage-limit pause and a sandbox restart. Scratch clones lived outside the repo. No raw game files are committed here.

How to read the evidence labels:
- **S1**: a file in an upstream repo at a pinned commit, read verbatim with git.
- **S2**: source code of an independent implementation, read only to understand it. Nothing was copied.
- **Lead**: read through WebFetch or WebSearch. WebFetch returns a page as rewritten by a small summarizing model, so a lead is never evidence by itself. No exact value (URL, number, date, column meaning) is taken from a lead.

## 1. What is in docs/inputs/

| Expected by spec | Found | Note |
|---|---|---|
| Sibling inputs (`docs/inputs/<sibling>/`) | none | The spec says "None". bc-dataset is the source of the IDs and the registry. This matches. |
| `docs/inputs/RECON_SEEDS.md` | present (43 lines) | Treated as hypotheses. Each lead is checked in sections 6 and 7. |

## 2. Reachability (A10)

Each host got one request with User-Agent `bc-dataset-recon/0.1 (+https://github.com/ASM-21/bc-dataset)`. A 403 was not retried, with one exception noted below.

| Host / URL | Shell (curl/git) | WebFetch / WebSearch | Date (UTC) |
|---|---|---|---|
| git.battlecatsmodding.org (BCData on Forgejo, the current upstream) | **blocked**: CONNECT 403. It was requested twice: once in the batch probe and once to read the error text. Both got 403. | WebFetch of the repo page **worked (lead)**. WebFetch of `/tags` and of `/src/branch/main/metadata.json` was refused with ROBOTS_DISALLOWED. WebFetch of `/robots.txt` **worked (lead)**: see section 5. | 2026-10-19 17:56Z (shell); 2026-10-19 (WebFetch) |
| codeberg.org (BCData, bcedd, tbcml, bccsv) | **blocked**: CONNECT 403 | WebFetch of fieryhenry/BCData failed with CLIENT_ERROR. WebFetch of fieryhenry/bccsv **worked (lead)**. | 2026-10-19 / 2026-10-21 |
| github.com web pages | HTTP 403 inside the tunnel (repo pages and `/search`) | WebFetch of github.com/Battle-Cats **worked (lead)** | 2026-10-19 / 2026-10-21 |
| github.com git smart HTTP (ls-remote, clone) | **ok** for public repos | n/a | 2026-10-19 / 2026-10-21 |
| api.github.com (search, repo metadata) | **blocked for non-session repos**. `gh api search/repositories` returns 403 ("sessions are bound to their configured repositories"). | n/a | 2026-10-19 / 2026-10-21 |
| raw.githubusercontent.com | **ok** (HTTP 200 on the BCData mirror README) | n/a | 2026-10-19 |
| battlecats.miraheze.org (canonical wiki) | **blocked**: CONNECT 403 | WebFetch failed with CLIENT_ERROR on Main_Page and Mightycat_(Rare_Cat). WebSearch confirms the pages exist (titles only). | 2026-10-19 / 2026-10-21 |
| battle-cats.fandom.com (older wiki) | **blocked**: CONNECT 403 | WebFetch of Killer_Cat_(Rare_Cat) **worked (lead)** | 2026-10-19 / 2026-10-21 |
| repos.ecosyste.ms | **blocked**: CONNECT 403 | WebFetch of `/topics/battle-cats` **worked (lead)** | 2026-10-21 |
| docs.rs | not tried in shell | WebFetch of `/crate/nyanko/0.1.0` **worked (lead)** | 2026-10-21 |

Process notes:
1. A `git log --name-only` run with rename detection on the blobless BCData clone pulled about 1.1 GB of blobs into scratch by accident. Rename detection was then turned off. Free disk stayed at about 29 GB throughout.
2. A `git ls-tree -l` call that would have fetched every blob was stopped before it finished.

## 3. BCData (fieryhenry): layout, versions, licence

### 3a. GitHub copy: https://github.com/fieryhenry/BCData (S1)

- Refs, from `git ls-remote` on 2026-10-19: a single branch `main` at `ce139aac2d644ecca895e90fc1151f8f1729ae74`, plus refs/pull/1-3. There are no tags.
- HEAD commit: 2026-06-18, "Mention how this is no longer used". `README.md` at that commit says new data now lives on the Forgejo instance (git.battlecatsmodding.org/fieryhenry/BCData) and that this copy is no longer used by new versions of the save editor. The repo's archived flag could not be read because the API was unavailable. The README confirms the move.
- Last data commits:
  - `17c393589350249d5e68e31e448947034753c262` (2025-11-06), "jp 15.0.0"
  - `f5303ad56baf7c3fa390040045c2d1aa695c1f38` (2025-10-21), "updated game data", which added `14.7.0en`, `14.7.0kr`, `14.7.0tw` and `14.7.2jp`
- Layout at HEAD: one top-level folder per `<version><region>`, with only the newest per region kept: `14.7.0en`, `14.7.0kr`, `14.7.0tw`, `15.0.0jp`. `latest.txt` lists exactly these four. Each folder holds `DataLocal/` and `resLocal/`. EN also has `resLocal_de`, `resLocal_es`, `resLocal_fr`, `resLocal_it` and `resLocal_th`. Older versions exist only in history: each data commit adds the new folder and deletes the old one. 218 add and delete events were listed (`git log --no-renames --diff-filter=AD`). There are also `*_server/` folders holding encrypted `.pack`/`.list` server files, which are out of scope.
- File formats: plain decrypted text. CSVs use `,` with optional `// comment` tails, and some files are TSV. Example: `14.7.0en/DataLocal/unit001.csv` has 3 rows, and the first row ends in `// ネコ`.
- Files that matter for v1 (names as listed in the tree at HEAD):
  - `DataLocal/unitNNN.csv`: 830 files in en, `unit001` to `unit830`
  - `DataLocal/t_unit.csv`: 752 lines in en, 2 header lines plus 750 rows
  - `DataLocal/unitbuy.csv` and `DataLocal/unitlevel.csv`: 830 lines each
  - `DataLocal/stage*.csv`, `MapStageData*_*.csv`, `MapData_*.csv`
  - names: `resLocal/Unit_Explanation<N>_en.csv` (first `|` field per row is a form name), `resLocal/Enemyname.tsv` (754 lines in en) and `resLocal/StageName*_en.csv`
- **No animation files.** No `.maanim` file is in the tree, which matters for attack frequency (section 4).
- Licence: no LICENSE, COPYING or NOTICE file exists in any commit of the history (`git log --all --name-only`). Status: **none found**.

### 3b. Forgejo: https://git.battlecatsmodding.org/fieryhenry/BCData (current upstream)

- Shell: blocked (CONNECT 403). Nothing was verified directly.
- Lead from WebFetch of the repo page on 2026-10-19:
  - top level holds `game_data/`, `lib/`, `metadata.json`, `run.sh`, `download.sh` and others
  - 58 commits, 24 tags, 24 releases
  - last data update about 2026-09-22
  - no licence file shown
  - the README describes tagging per region and version, and attaching a tar.xz archive with `DataLocal`, `resLocal` and `resLocal_<lang>` to each release
- Second lead, S1 for what it claims: `scripts/game-data/README.md` in thasmin/bcplanner at `128e2b2acbafbc21ad4e4a1a2525bc399648d810` documents the layout `game_data/<lang>/<version>/DataLocal/` and gives `git clone https://git.battlecatsmodding.org/fieryhenry/BCData.git` as the way to get it. This is one consumer's description, not the upstream itself.
- Version-to-commit mapping, tag names and the `metadata.json` schema are **unverified**. WebFetch was robots-refused on those paths.
- **robots.txt, read exactly (added 2026-10-23).** A recon run in GitHub Actions fetched https://git.battlecatsmodding.org/robots.txt on 2026-10-22: HTTP 200, 1,489 bytes, SHA-256 83e400f6d6889795dc289e78c84681912a5816bed8877aebbd2bd05c4cf26102. Its first line reads "# The default Forgejo robots.txt". For `User-agent: *` it disallows, among others, `/api/`, `/*/*/src/`, `/*/*/raw/`, `/*/*/commit/`, `/*/*/commits/`, `/*/*/tags`, `/*/*/branches`, `/*/*/archive/`, `/*/*/releases/download` and `/*.bundle$`. It does not list git's smart-HTTP clone and fetch paths. So the Stage 1 lead that robots.txt "bars automated pulls" was too broad: it bars those web paths, not a git fetch. The live fetch stays off until Andrew decides (D-2, D-38).
- **Capture hash confirmed (2026-10-31).** The orchestrator hashed the robots.txt capture on 2026-10-31: SHA-256 83e400f6d6889795dc289e78c84681912a5816bed8877aebbd2bd05c4cf26102, 1,489 bytes, matching the value above. The capture is kept in Andrew's private backup repository ASM-21/bc-suite-wip, branch main, at `captures/robots_git.battlecatsmodding.org.txt` (recon run 39859381455). This settles item 2 of audit 2's "Needs a browser or a human".

- **Layout read from GitHub Actions (2026-11-09).** A one-off workflow in Andrew's private workspace (run 42688875818) made one blobless, depth-1 git clone: HEAD 8644713249966c10a880e056c2f3e58fe21cd4a3 (2026-10-24, "update metadata"), 608,331 files; version folders at `game_data/<region>/<version>/` with `DataLocal/` and `resLocal/` as in the GitHub copy; `metadata.json` at the top; no `latest.txt`. Newest versions per its GitLab mirror's metadata.json: en, kr and tw 15.6.1, jp 15.7.2. The en 14.7.0 Map_option.csv header has 17 columns ending in マップ名. OQ-1 settled. Route: git fetch from Forgejo (D-57, D-58); the GitLab mirror is not used, because gitlab.com's robots.txt disallows its archive and clone paths.

### 3c. Codeberg BCData

- Blocked in shell. WebFetch failed. **Not verified.**

## 4. Column semantics: three independent readings plus a numeric cross-check

### 4a. Sources read

| Source | Pin | Licence evidence | Used as |
|---|---|---|---|
| battlecatsultimate/BCU_java_util_common | `8920447e73bea56289a2da5a2a9294e24ff08c67` (2026-06-10). Also the submodule pin in BCU-java-PC. | No LICENSE file in the tree; only `README.md`. **none found** | S2 (read only) |
| battlecatsultimate/BCU-java-PC | `3e77c4bcea0e2a3b236705f4baa853989107108b` (2026-08-21) | No LICENSE file; `pom.xml` has no licence. **none found** | S2 (display conventions) |
| Battle-Cats-Complete/Battle-Cats-Complete, crate `data/` (`nyanko` 0.10.0) | `9597acbc7e3ef8e277b691dc376a108a886b41c8` (2026-10-17) | `data/LICENSE` is Apache-2.0, and `data/Cargo.toml` says `license = "Apache-2.0"`. The root `LICENSE` (the app) is PolyForm Noncommercial 1.0.0. | S2. Its column tables state index, field and scale explicitly. |
| battlecatsinfo/battlecatsinfo.github.io | `4baf8c1b468230a14f9350d646f60d888e3fe75d` (2026-10-16) | `LICENSE`: MIT, "Copyright (c) 2026 battlecatsinfo" | Independent interpreted output (TSV), used for the numeric cross-check. Its extractor code is not in the repo. |

### 4b. Core column mapping (`unitNNN.csv`, one row per form)

Notation:
- Raw index 0-based. "x2" means raw value times 2 gives frames.
- BCU: `battle/data/DataUnit.java` lines 27-41 and `DefaultData.getTBA()` (returns `tba * 2`).
- nyanko: `data/src/cat/unit/unitid.rs` `COLUMNS`, lines 33-46.
- Frames per second: both BCU `MainBCU.toSeconds` (`in / 30.0`) and the nyanko `Entity` doc say 30.

| Raw idx | Meaning | BCU | nyanko | battlecatsinfo `catstat.tsv` | Status |
|---|---|---|---|---|---|
| 0 | base HP | `hp` | `hitpoints` | `health_point` | cross-checked |
| 1 | knockback count | `hb` | `knockbacks` | `knockbacks` | cross-checked |
| 2 | movement speed | `speed` | `speed` | `speed` | cross-checked |
| 3 | attack 1 damage | `atk` | `attack_1_damage` | `attack_power_1` | cross-checked |
| 4 | time between attacks, x2 = frames | `tba` (x2) | `attack_cooldown`, Double | `time_between_attacks` (= raw x2) | cross-checked |
| 5 | range | `range` | `standing_range` | `range` | cross-checked |
| 6 | cost before chapter multiplier | `price`; BCU shows `price * (1 + sta*0.5)` | `eoc1_cost` ("before chapter cost multipliers") | `price` (= raw) | cross-checked as raw. The in-game displayed cost is UNKNOWN (see OQ-3). |
| 7 | recharge, x2 = frames | `respawn = ints[7]*2` | `cooldown`, Double | `cd` (= raw x2) | cross-checked |
| 13 | foreswing of attack 1, frames | `pre` | `time_until_attack_1` | `preswing_1` | cross-checked |
| 59, 60 | attack 2 and 3 damage | `atk1`, `atk2` | `attack_2_damage`, `attack_3_damage` | `attack_power_2/3` | two code sources (not numerically tested) |

Enemies, `t_unit.csv`: 2 header lines are skipped, and row k after them is enemy_id k. Sources: BCU `pack/PackData.java` lines 155-159 (`qs.poll()` twice) and `DataEnemy.fillData` lines 29-42; nyanko `data/src/enemy/unit/t_unit.rs` (`HEADER_LINES = 2`, `COLUMNS` lines 55-67). The mapping is hp 0, knockbacks 1, speed 2, attack 1 damage 3, time between attacks 4 (x2), range 5, money drop 6, foreswing 12. All are **cross-checked** in code and in numbers.

### 4c. Numeric cross-check (scratch script, not committed product code)

Method:
- Compared raw BCData mirror `14.7.0en` at `f5303ad5`/`ce139aac` (indices as above) with battlecatsinfo TSVs at `4baf8c1b`. Those TSVs are built from JP 15.7.1 / TW 15.5 per its `data/config.json`.
- Unit IDs: unit_id = file number minus 1.
- Run on 2026-10-21.

| Table | Rows compared | Agreement per column |
|---|---|---|
| unit forms | 830 units, 2,071 forms | hp 99.6%; knockbacks 99.9%; speed 99.8%; attack 1 99.7%; time between attacks (x2) 99.9%; range 99.9%; raw cost 99.9%; recharge (x2) 99.9%; foreswing 99.9% |
| enemies | 750 | 100.0% on all 8 columns (hp, knockbacks, speed, attack 1, time between attacks x2, range, money drop, foreswing) |

What the mismatches look like:
- They are few and concentrated in a handful of unit IDs, for example 449, 455, 712, 719, 725, 746 and 788. Most are in the third form.
- They fit the version gap (EN 14.7.0 against JP 15.7.1), but this is **not verified**.
- Unit 788 differs on every column, so it may be a placeholder or changed unit in one of the versions.

Two caveats on independence:
1. battlecatsinfo's extractor is not public. The agreement shows that it reads the same raw index with the same x2 scale, under the column names it chose.
2. BCU and nyanko are separate codebases in different languages, but nyanko may have learned from BCU. This was not checked.
3. Update, 2026-10-23 (decision D-29): nyanko says parts of it were derived from the game, and a comment mentions the decompilation, so it is kept as a source read for understanding only. It does not count toward `cross-checked`; BCU plus the battlecatsinfo value agreement does.

Together, three readings agree on the index-to-meaning mapping for every core column. Under the spec's registry rules a column still needs the wiki sample check before `confirmed`, so in the registry these stay `single-source` until a human records that check.

### 4d. Findings that change scope

- **Attack frequency (full attack cycle) cannot come from DataLocal alone.**
  - BCU `DefaultData.getItv()` = `getLongPre() + max(getTBA() - 1, getPost())`, and `getPost()` uses `getAnimLen()`, which is the animation length.
  - nyanko `Entity::attack_cycle(frames)` also takes the measured animation length as input.
  - The BCData mirror has no `.maanim` files.
  - So v1 can publish foreswing and time between attacks, but not attack frequency.
- **Form count is not the row count.**
  - 792 of 830 raw unit files have 3 rows, 17 have 4, 18 have 1 and 3 have 2.
  - battlecatsinfo lists 442 units with 2 forms. Forms differ because of version and naming, so the number of real forms must come from another file. See OQ-5.
  - Form names come from BCU `Data.SUFX = {"f","c","s","u"}`, which is 4 suffixes (S2, `util/Data.java` line 1921).
- **Unit ID base differs between consumers.**
  - battlecatsinfo `catstat.tsv` uses id 0 for the Cat (raw `unit001.csv`).
  - thasmin/bcplanner `public/data/bc-en.json` keys the Cat as `"1"`.
  - The canonical scheme must pick one and document it. See DECISIONS D-6.
- **Stage spawn lines have quirks.**
  - BCU `util/stage/Stage.java` lines 213-250 subtracts 2 from the enemy id and doubles three timing fields.
  - It also applies a heuristic that swaps magnification fields (line 224).
  - nyanko has its own stage parser (`data/src/chapter/stage.rs`).
  - stage_spawns needs careful two-source work in Stage 2, or deferral.

## 5. Licence and terms evidence

| Upstream | What I would depend on | Licence | Terms signals |
|---|---|---|---|
| BCData (GitHub copy) | raw decrypted files (input only, never committed) | **none found** in any commit | README says the copy is no longer used. Upstream code is not copied. |
| BCData (Forgejo) | raw files for current versions | **none found**. Update 2026-11-09: the maintainer's own statement settles it for his part: "the data is from the game so don't worry about a license or terms (from me anyway)"; he asks only for credit, and agreed to automated fetches ("my server should be able to handle that") and to derived tables being published (D-57). The game data is PONOS's. | **robots.txt (read exactly on 2026-10-22, section 3b):** Forgejo's default file. For all user agents it disallows the web paths for raw files, source views, archives, release downloads, tags, branches and the API; it does not list git's clone and fetch paths. A scheduled bot fetch of releases or raw files through the web paths would go against it; a git fetch is not covered. See decisions D-2 and D-38. |
| Codeberg (BCData, bccsv) | none in v1 | bccsv: GPLv3 per the README (lead) | not reachable |
| Battle Cats Ultimate (both repos) | understanding only (S2) | **none found** | Not copied (CLAUDE.md section 3). |
| nyanko (`data/` crate in Battle-Cats-Complete) | understanding (S2). Could be cited as a column source. | **Apache-2.0** (S1: `data/LICENSE`, `data/Cargo.toml`). The rest of the repo is PolyForm Noncommercial. | The README asks users to supply their own game files and keys. Our tool uses no keys. |
| battlecatsinfo | cross-check of values. Optionally, its data as a second numeric source. | **MIT** (S1: `LICENSE`). Covers their code and compilation. Game data rights remain PONOS's. | The README says linked resources are "reproduced with the permission of the author". |
| Miraheze wiki | citations and human sample checks | not read (unreachable) | Wiki licence UNKNOWN. Recorded in OPEN_QUESTIONS. |
| Fandom wiki | none | not read (no footer in the WebFetch output) | n/a |
| PONOS game data | the facts in the tables | proprietary to PONOS | No terms of service were read (out of reach here). The suite policy is facts only: names and numbers, no assets, takedown on request. |

## 6. Version facts

| Claim | Evidence | Status |
|---|---|---|
| JP is on 15.7 | battlecatsinfo `data/config.json` at `4baf8c1b`: `"japan": "15.7.1"` (S1) | single-source |
| TW version | same file: `"taiwan": "15.5"` (S1) | single-source |
| EN (global) on 15.6 | no S1 found. The mirror stops at 14.7.0en. | unverified |
| KR version | mirror stops at 14.7.0kr | unverified |
| BCData gets a commit per release with messages like "jp 15.6.0 data" | Mirror commit messages ("jp 15.0.0", "jp 14.6 data", "jp 14.5.0 data") fit that style up to Nov 2025. Forgejo was not readable. | single-source (mirror only) |
| Fandom wiki is stale after 13.6 | WebFetch lead: the Killer Cat page says "up-to-date until version 13.6" | lead only |

## 7. Existing tools and name collisions

GitHub repository search (API and web) is **not available** in this sandbox. The partial checks run instead:
- `git ls-remote` on candidate names
- WebSearch with several queries
- the repos.ecosyste.ms topic page for `battle-cats` (via WebFetch)

| Tool | What it does | Maintained? (last commit) | Licence | Overlap with bc-dataset |
|---|---|---|---|---|
| **battlecatsinfo/battlecatsinfo.github.io** | Static info site. Commits interpreted TSVs (`cat.tsv`, `catstat.tsv`, `enemy.tsv`, `stage.tsv`, `map.tsv`, combos, gacha and more) with named columns. JP and TW names; EN names from Fandom. | yes (2026-10-16) | MIT | **High for units, enemies and stages, JP/TW only.** No per-column sources or status, no data dictionary, no EN/KR stat sets, no release assets or provenance, and the extractor is not public. |
| **nyanko** (Battle-Cats-Complete `data/`, also published as a crate) | Rust library that parses raw game files into named structs, including published column tables | yes (2026-10-17) | Apache-2.0 (crate) | **Medium.** It is a parser, not a published dataset, but it is the best licensed column-semantics source found. |
| thasmin/bcplanner (CatPlanner) | Gacha and roll planner web app. Builds `public/data/bc-en.json` from BCData (EN only, raw-valued stats). | yes (2026-09-19) | **none found** (no LICENSE; no licence in package.json) | Low to medium. EN unit stats embedded in an app, 1-based IDs. |
| theusaf/battlecats-enemy-data | Enemy appearances JSON scraped from battlecats-db and the wiki | moderately (2026-06-05) | MIT in package.json; no LICENSE file | Low. Built on a closed-site scrape the suite avoids. |
| nicholas-c-git/battle-cats-ml (seed lead) | ML to predict banner appearances, with event TSVs from 2018 on | yes (2026-09-22) | none found | None for bc-dataset (may matter for bc-events) |
| Battle-Cats org (seed lead) | `seed-tracker` (Angular pRNG seed tracker) and a github.io site | no (2018) | not shown | None |
| fieryhenry/bccsv (Codeberg, lead) | Rust library to read and write the game's CSVs and TSVs | yes per lead (2026-10-18) | GPLv3 (lead) | Possible column source. Not readable here. |
| piggecutlet/battlecats-events, bctggbcxghbn-blip/game-event-calendar, GeckMan/Battle-Cats-Progress-Tracker, twkim96/catsroll | exist (ls-remote ok, 2026-10-21). Contents not inspected because they belong to sibling tools. | n/a | n/a | n/a for bc-dataset |

Name collision checks, all partial:
- `ASM-21/bc-dataset`, `ASM-21/bc-tables` and `ASM-21/bc-opendata` are not public: ls-remote asks for credentials, as it does for a missing repo.
- WebSearch for `"bc-dataset"`, `"bc-tables"` and `"bc-opendata"` with Battle Cats terms found no Battle Cats project by those names. Hits were unrelated, for example bcgov/bcdata, an R package for British Columbia data.
- The ecosyste.ms `battle-cats` topic page lists 21 repos. None is named bc-dataset, bc-tables or bc-opendata.
- One risk: "bc-dataset" is close to the upstream's own name "BCData", which could confuse players. See D-9.
