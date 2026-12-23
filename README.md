# bc-dataset

Clean, documented Battle Cats data tables (units, unit forms, abilities, enemies and their abilities, stages, stage enemy spawns, stage restrictions, star levels and names) as CSV, Parquet and JSON for the EN, JP, KR and TW versions of the game, for spreadsheet users, analysts and tool authors.
These are interpreted tables, not raw files: every column has a name, a unit, a meaning, its sources and a verification status. For the raw decrypted game files, see fieryhenry's BCData.
Unofficial fan project for The Battle Cats (にゃんこ大戦争).

> Warning: this tool never asks for, stores or sends transfer codes, confirmation codes or any account data. Never paste them anywhere.

<!-- caveat:stale-mirror -->**Scope today.** The tables are built from the live upstream, BCData on Forgejo, at commit <!-- claim:source-commit -->e7e23f5<!-- /claim --> (fetched on <!-- claim:retrieved-date -->2026-12-14<!-- /claim -->): EN, KR and TW are game version <!-- claim:version-en -->16.0.0<!-- /claim -->, JP is <!-- claim:version-jp -->16.1.0<!-- /claim -->. Its maintainer agreed on 2026-11-09 to automated fetches (docs/DECISIONS.md D-57). That build passed every gate, and the scheduled build now asks Forgejo once a day whether it has moved; a newer game version reaches these tables only after BCData has it and a new build passes every gate (D-68, docs/LIVE_DATA.md). The recorded wiki sample was compared with the earlier EN 14.7.0 tables and has not been repeated on these versions (D-54). Stages cover the map-based stage families only, not the main chapters, and not yet the RPR family that appeared in 15.6.0 (OQ-32); stage restrictions and star levels cover the <!-- claim:links-jp-count -->10<!-- /claim --> families whose link to the game's map numbers is known (docs/ID_SCHEME.md). The full tables are published as one GitHub release per region and game version (see "Install and usage"); `samples/` holds 20-row samples you can open without downloading anything.

## Use it in 30 seconds

Open `samples/en/unit_form_stats.csv` in Excel or Google Sheets (File, Import, Upload). Or, with Python and pandas:

```python
import pandas as pd
stats = pd.read_csv("samples/en/unit_form_stats.csv")
print(stats.loc[stats.unit_id == 0, ["form", "hp", "attack_1_damage", "range"]].to_string(index=False))
```

The same three lines are in `examples/quickstart_pandas.py`. Run from a clone of this repo, after `pip install pandas`:

```console example
$ python examples/quickstart_pandas.py
 form  hp  attack_1_damage  range
    0 100                8    140
    1 100                8    140
    2 200               16    140
```

Or with DuckDB (`pip install duckdb`), the three enemies with the most hit points in the EN sample:

```python
import duckdb
sql = "SELECT enemy_id, hp, attack_1_damage, range FROM 'samples/en/enemy_stats.csv' ORDER BY hp DESC LIMIT 3"
print(duckdb.sql(sql).fetchall())
```

```console example
$ python examples/quickstart_duckdb.py
[(18, 99999, 2000, 340), (17, 35000, 500, 150), (11, 15000, 500, 40)]
```

Values are level 1 for cats and 100% magnification for enemies. `unit_id` 0 is the Cat; IDs are 0-based, and `unit_id` is the number the wiki's Cat Release Order uses. For enemies, the wiki's Enemy Release Order numbers 2 higher (`enemy_id` 0, Doge, is its enemy 2), while its version update pages list new enemies by `enemy_id` itself (docs/ID_SCHEME.md).

## Example output

Rows per table in the current build (from `data/state/`, written by the pipeline):

| Table | en | jp | kr | tw |
|---|---|---|---|---|
| units | <!-- claim:rows-en-units -->886<!-- /claim --> | <!-- claim:rows-jp-units -->880<!-- /claim --> | <!-- claim:rows-kr-units -->887<!-- /claim --> | <!-- claim:rows-tw-units -->886<!-- /claim --> |
| unit_forms | <!-- claim:rows-en-unit_forms -->2,180<!-- /claim --> | <!-- claim:rows-jp-unit_forms -->2,174<!-- /claim --> | <!-- claim:rows-kr-unit_forms -->2,182<!-- /claim --> | <!-- claim:rows-tw-unit_forms -->2,179<!-- /claim --> |
| unit_form_stats | <!-- claim:rows-en-unit_form_stats -->2,180<!-- /claim --> | <!-- claim:rows-jp-unit_form_stats -->2,174<!-- /claim --> | <!-- claim:rows-kr-unit_form_stats -->2,182<!-- /claim --> | <!-- claim:rows-tw-unit_form_stats -->2,179<!-- /claim --> |
| unit_form_abilities | <!-- claim:rows-en-unit_form_abilities -->4,316<!-- /claim --> | <!-- claim:rows-jp-unit_form_abilities -->4,319<!-- /claim --> | <!-- claim:rows-kr-unit_form_abilities -->4,330<!-- /claim --> | <!-- claim:rows-tw-unit_form_abilities -->4,315<!-- /claim --> |
| enemies | <!-- claim:rows-en-enemies -->800<!-- /claim --> | <!-- claim:rows-jp-enemies -->804<!-- /claim --> | <!-- claim:rows-kr-enemies -->800<!-- /claim --> | <!-- claim:rows-tw-enemies -->800<!-- /claim --> |
| enemy_stats | <!-- claim:rows-en-enemy_stats -->800<!-- /claim --> | <!-- claim:rows-jp-enemy_stats -->804<!-- /claim --> | <!-- claim:rows-kr-enemy_stats -->800<!-- /claim --> | <!-- claim:rows-tw-enemy_stats -->800<!-- /claim --> |
| names | <!-- claim:rows-en-names -->7,603<!-- /claim --> | <!-- claim:rows-jp-names -->8,199<!-- /claim --> | <!-- claim:rows-kr-names -->7,614<!-- /claim --> | <!-- claim:rows-tw-names -->7,678<!-- /claim --> |
| stages | <!-- claim:rows-en-stages -->5,521<!-- /claim --> | <!-- claim:rows-jp-stages -->5,577<!-- /claim --> | <!-- claim:rows-kr-stages -->5,521<!-- /claim --> | <!-- claim:rows-tw-stages -->5,521<!-- /claim --> |
| stage_spawns | <!-- claim:rows-en-stage_spawns -->54,566<!-- /claim --> | <!-- claim:rows-jp-stage_spawns -->54,876<!-- /claim --> | <!-- claim:rows-kr-stage_spawns -->54,566<!-- /claim --> | <!-- claim:rows-tw-stage_spawns -->54,566<!-- /claim --> |
| stage_families | <!-- claim:rows-en-stage_families -->18<!-- /claim --> | <!-- claim:rows-jp-stage_families -->18<!-- /claim --> | <!-- claim:rows-kr-stage_families -->18<!-- /claim --> | <!-- claim:rows-tw-stage_families -->18<!-- /claim --> |
| stage_maps | <!-- claim:rows-en-stage_maps -->1,146<!-- /claim --> | <!-- claim:rows-jp-stage_maps -->1,160<!-- /claim --> | <!-- claim:rows-kr-stage_maps -->1,146<!-- /claim --> | <!-- claim:rows-tw-stage_maps -->1,146<!-- /claim --> |
| stage_restrictions | <!-- claim:rows-en-stage_restrictions -->1,417<!-- /claim --> | <!-- claim:rows-jp-stage_restrictions -->1,417<!-- /claim --> | <!-- claim:rows-kr-stage_restrictions -->1,417<!-- /claim --> | <!-- claim:rows-tw-stage_restrictions -->1,417<!-- /claim --> |
| unit_groups | <!-- claim:rows-en-unit_groups -->9<!-- /claim --> | <!-- claim:rows-jp-unit_groups -->9<!-- /claim --> | <!-- claim:rows-kr-unit_groups -->9<!-- /claim --> | <!-- claim:rows-tw-unit_groups -->9<!-- /claim --> |
| unit_group_members | <!-- claim:rows-en-unit_group_members -->33<!-- /claim --> | <!-- claim:rows-jp-unit_group_members -->33<!-- /claim --> | <!-- claim:rows-kr-unit_group_members -->33<!-- /claim --> | <!-- claim:rows-tw-unit_group_members -->33<!-- /claim --> |
| enemy_abilities | <!-- claim:rows-en-enemy_abilities -->1,039<!-- /claim --> | <!-- claim:rows-jp-enemy_abilities -->1,047<!-- /claim --> | <!-- claim:rows-kr-enemy_abilities -->1,039<!-- /claim --> | <!-- claim:rows-tw-enemy_abilities -->1,039<!-- /claim --> |

Each release also has `_columns` (the registry slice: every column with its meaning, sources and status) and `_versions` (source commit, retrieval time, row counts and CSV hashes).

## What it is not

- Not the raw game files. Those are in BCData (fieryhenry).
- Not a wiki. For what an ability or stat does in battle, read the [Battle Cats Wiki on Miraheze](https://battlecats.miraheze.org/).
- Not a calculator. Stats are base values; level, treasure, talent and combo effects are left to tools such as bc-calc in this suite.
- No images, sprites, animations, sounds or in-game descriptions. Names and numbers only.
- No main-chapter stages yet, no star levels for the <!-- claim:links-jp-unknown-count -->8<!-- /claim --> stage families whose map link is unknown (they have no stage restriction rules in these files), no talents, combos, drops or banners (see ROADMAP.md).

Sibling tools in this suite: bc-events, bc-calc, bc-changes, bc-checklist and bc-counters (repos under https://github.com/ASM-21). Other community projects: [battlecatsinfo](https://github.com/battlecatsinfo/battlecatsinfo.github.io) (interpreted JP and TW tables and a site) and [Battle Cats Ultimate](https://github.com/battlecatsultimate).

## How accurate it is

Every column and ability has two labels. The suite label says how many independent sources agree. The registry status says whether the wiki sample check has been recorded.

| Suite label | What it means | Columns and abilities |
|---|---|---|
| verified-in-game | Matches a person's in-game observation stored in tests/golden/ | <!-- claim:verification-verified-in-game -->0<!-- /claim --> |
| cross-checked | Two sources agree and have been shown to work independently | <!-- claim:verification-cross-checked -->0<!-- /claim --> |
| cross-checked\* | Two counted sources agree, but their independence is not shown yet (decision D-41) | <!-- claim:verification-cross-checked-star -->20<!-- /claim --> |
| single-source | One counted source only (BCU, or the wiki sample where no BCU reading applies), or a derived rule; most columns also agree value by value with battlecatsinfo, a consistency check that is not counted (D-53) | <!-- claim:verification-single-source -->263<!-- /claim --> |
| unverified | No source; never published | <!-- claim:verification-unverified -->0<!-- /claim --> |

Consistency check (it catches reading errors, but it is not a second source, D-53): on EN <!-- claim:xcheck-version-en -->15.6.1<!-- /claim -->, the stat columns agree with battlecatsinfo's own tables on <!-- claim:xcheck-range-en-unit_form_stats -->100.0%<!-- /claim --> of unit forms and <!-- claim:xcheck-range-en-enemy_stats -->100.0%<!-- /claim --> of enemies (battlecatsinfo is built from JP 15.7.1 and TW 15.5, so a few differences are regional or version differences; docs/DECISIONS.md D-67 explains each one). For stages, on JP <!-- claim:stagecheck-version-jp -->15.7.2<!-- /claim -->, <!-- claim:stagecheck-jp-stages_paired -->5,501<!-- /claim --> stages were paired with battlecatsinfo's `stage.tsv`, and <!-- claim:stagecheck-jp-equal_lists -->5,473<!-- /claim --> of them have the same enemy list, line by line; that share is the evidence for the stage `enemy_id` column. On the <!-- claim:stagecheck-jp-lines -->54,062<!-- /claim --> spawn lines of the stages whose enemy lists match, agreement per spawn column, rounded to one decimal, is <!-- claim:stagecheck-range-jp-stage_spawns -->100.0%<!-- /claim --> (for `enemy_id` this is true by construction) (a handful of single-line differences are listed in registry/checks/battlecatsinfo_stage_crosscheck.yml).

New in schema 1.3.0: enemy abilities and immunities agree with battlecatsinfo on <!-- claim:enemyab-jp-presence-range -->100.0%<!-- /claim --> of JP enemies (presence) and <!-- claim:enemyab-jp-parameters-range -->100.0%<!-- /claim --> of their parameters; stage restriction rules on <!-- claim:rules-jp-range -->100.0%<!-- /claim --> per column for <!-- claim:rules-jp-compared -->306<!-- /claim --> rules; star levels on <!-- claim:mapstars-jp-range -->100.0%<!-- /claim --> of maps. These two figures show the values were read from the right cells; they are not evidence for the link itself, because the link was chosen as the map numbers where these rows agree with battlecatsinfo (D-44). Which stage family a restriction or star list belongs to rests on battlecatsinfo alone (single-source; see the caveat `map-link-single-source` in docs/ACCURACY.md).

<!-- caveat:xcheck-independence -->**battlecatsinfo is a consistency check, not a second source.** Battle Cats Ultimate (BCU) is the counted source for column meanings, joined by the recorded wiki sample where one exists (D-54). battlecatsinfo's published tables hold the same values for almost every column, and that comparison stays: it shows the raw files were read from the right cells. But its main developer wrote on its [issue 50](https://github.com/battlecatsinfo/battlecatsinfo.github.io/issues/50) (2026-11-05): "In the early stages of this project, most of the formulas were indeed referenced from the Battle Cats Ulimate project, but we also ensured the reliability of our data through in-game verification. [...] However, not all of our data are 100% verified." Two readings that share BCU's formulas are not independent (CLAUDE.md A3), so under Andrew's rule of 2026-10-31 (D-41) every column that rested on BCU plus battlecatsinfo is now `single-source` (decision D-53). Their in-game checks are not named per value or stored here, so none becomes verified-in-game. The nyanko crate is cited only to help understanding and never counts as a source, because parts of it say they were derived from the game itself (decision D-29). Details: [docs/ACCURACY.md](docs/ACCURACY.md) and [docs/AUDIT.md](docs/AUDIT.md).

<!-- caveat:not-wiki-checked -->**The wiki sample covers a few columns only, and confirms none.** On 2026-11-06 the spec's wiki sample (10 units, 10 enemies, 5 stages, EN) was recorded for <!-- claim:verification-cross-checked-star -->20<!-- /claim --> columns, with no value that differs (registry/checks/wiki_sample_*.csv). It was compared with the EN 14.7.0 tables of that time and stays as recorded; it has not been repeated on EN <!-- claim:version-en -->16.0.0<!-- /claim --> (D-68). Those columns are `cross-checked*`: the wiki has not been shown to be independent of BCU (D-54). Every registry status stays `single-source`, because `confirmed` needs two independent sources. Every other column has had no wiki check. Details: [docs/ACCURACY.md](docs/ACCURACY.md).

## Install and usage

**Just the data.** Each region and game version has a release tagged like `en-15.6.1` with `bc-dataset-en-15.6.1.zip` (CSV, Parquet and JSON for every table) and `SHA256SUMS`. `LATEST.json` lists the newest zip per region with its SHA-256. The single file `bcds.py` (standard library only) downloads a zip, checks the hash and loads a table:

```python
import bcds
rows = bcds.load("unit_form_stats", region="en")   # list of dicts
```

**Excel or Google Sheets.** Unzip, then open or import a file from `csv/`. Empty cells mean "not applicable". Booleans are `true` or `false`.

**SQL.** `examples/top_hp.sql` is plain SQL over `unit_form_stats`. With DuckDB:

```console example
$ python examples/run_sql.py
4 2 1000
3 2 800
6 0 700
6 1 700
1 2 600
```

**The pipeline.** Python 3.12 or later. The pipeline reads `registry/`, `schemas/` and `docs/` from the repo, so run it from the root folder of a clone:

```sh
git clone https://github.com/ASM-21/bc-dataset
cd bc-dataset
pip install .
bc-dataset --help
```

```console example
$ python -m bc_dataset run --input fixtures/SYNTHETIC_bcdata --work build/demo
en-0.1.0: bc-dataset-en-0.1.0.zip ok
jp-0.1.1: bc-dataset-jp-0.1.1.zip ok
```

That builds, validates and packages the SYNTHETIC fixture (made-up data that tests the plumbing). The real pipeline is `bc-dataset fetch`, `build`, `validate`, `release`; see docs/MAINTAINING.md. Exit codes: 0 ok, 1 a validation gate failed, 2 a setup or input problem, 3 the source is disabled, 4 the upstream answered HTTP 403 or 429 (the run stopped without retrying; wait before the next one).

## Data dictionary

[docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) lists every column with its type, unit and status. It is generated from the JSON Schemas in `schemas/`, which are generated from the column registry `registry/columns.yml`. How a column gets its status: [docs/HOW_COLUMNS_WERE_CONFIRMED.md](docs/HOW_COLUMNS_WERE_CONFIRMED.md). IDs and keys: [docs/ID_SCHEME.md](docs/ID_SCHEME.md).

## FAQ

- **How is this different from BCData?** BCData has the raw decrypted files. This repo turns some of them into tables with named, documented columns and a status per column.
- **Why are some columns missing?** A raw column is published only when its meaning has a source. Others are listed by index in the registry and never published.
- **Why no images or descriptions?** Names and numbers only, to respect PONOS's rights.
- **Why does unit_id start at 0?** It follows the raw file number minus 1, as battlecatsinfo does.

More: [docs/FAQ.md](docs/FAQ.md).

## Report a wrong value or contribute

Use the "Report a wrong value" issue form (game version, region, what the game or wiki shows, what this dataset shows, evidence). To suggest what an unpublished raw column means, use "Propose a column meaning". See [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits, license and non-affiliation

- Raw data: game data sourced from [BCData](https://git.battlecatsmodding.org/fieryhenry/BCData) which is hosted by [fieryhenry](https://codeberg.org/fieryhenry). fieryhenry agreed on 2026-11-09 to automated fetches and to derived tables being published with credit, and sets no licence or terms of his own for it; the game data itself belongs to PONOS (docs/DECISIONS.md D-57). The current tables come from BCData on Forgejo at commit <!-- claim:source-commit -->e7e23f5<!-- /claim --> (D-68); earlier builds used the older [GitHub copy](https://github.com/fieryhenry/BCData) of BCData.
- Column meanings learned from [Battle Cats Ultimate](https://github.com/battlecatsultimate/BCU_java_util_common) (no licence file found; read only) and the nyanko data crate in [Battle-Cats-Complete](https://github.com/Battle-Cats-Complete/Battle-Cats-Complete) (Apache-2.0; cited for understanding, not counted as a source, D-29).
- Values, including stage spawn lines, compared with [battlecatsinfo](https://github.com/battlecatsinfo/battlecatsinfo.github.io) (MIT; 中文網 in Chinese) as a consistency check.
- Explanations of game terms, and the sampled values in registry/checks/wiki_sample_*.csv: the [Battle Cats Wiki on Miraheze](https://battlecats.miraheze.org/) (CC BY-SA 4.0). Only values and page revision links are recorded; no wiki text is copied.

No code was copied from any of them. Code and docs are under the Apache License 2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE)). To ask for removal of any content, see [docs/TAKEDOWN.md](docs/TAKEDOWN.md).

Unofficial fan project. Not affiliated with or endorsed by PONOS Corp. The Battle Cats, its names and its game data are the property of PONOS.
