# FAQ

**How is this different from BCData?**
BCData (fieryhenry) publishes the raw decrypted game files, version by version. Those files are numeric tables without column names; their meaning lives in tool source code. bc-dataset reads some of them and publishes tables with named columns, units, meanings, sources and a verification status for every column.

**How is it different from battlecatsinfo?**
battlecatsinfo publishes interpreted JP and TW tables for its own site, and this dataset checks its values against them. bc-dataset adds EN and KR, a documented column registry with sources and statuses, versioned release files with hashes, and CSV and Parquet output (decision D-10).

**Why are some columns missing?**
A raw column is published only when two sources agree on what it means (or one source, labelled as such). The rest are listed by index under `not_published` in registry/columns.yml and never published. If you know what one means, use the "Propose a column meaning" issue form with evidence.

**Why no images, sprites or descriptions?**
The game's art, sounds and text belong to PONOS. This dataset publishes names and numbers only.

**Why does unit_id start at 0? Another site calls the Cat 1.**
`unit_id` is the raw file number minus 1, so `unit001.csv` (the Cat) is 0, the same as battlecatsinfo. Some tools number from 1. See docs/ID_SCHEME.md.

**Is the cost column the cost I see in battle?**
Not necessarily. `cost_eoc1_raw` is the stored value before the chapter cost multiplier. BCU multiplies it by a chapter factor. Until a wiki check confirms the relationship, the column keeps "raw" in its name (OQ-3).

**Where is attack frequency?**
Not published. Both sources compute it from the attack animation length, and the data used here has no animation files. `time_between_attacks_frames` and `foreswing_frames` are published; they are parts of the cycle, not the whole (OQ-15).

**Why do some units have 2 forms in one region and 3 in another?**
The form count is read from each region's own picture book file, `nyankoPictureBookData.csv` (docs/ID_SCHEME.md, D-60). A form that one region's files already have and another's do not yet changes the count, and so does the game version: for example Voli has 3 forms in EN <!-- claim:version-en -->16.0.0<!-- /claim --> and 4 in JP <!-- claim:version-jp -->16.1.0<!-- /claim -->, because the wiki dates its Ultra Form to version 15.7 (registry/checks/wiki_form_counts.csv). Differences between regions are listed in registry/regional_differences.yml.

**Which game version is the data from?**
EN, KR and TW <!-- claim:version-en -->16.0.0<!-- /claim --> and JP <!-- claim:version-jp -->16.1.0<!-- /claim -->, from BCData on Forgejo at commit <!-- claim:source-commit -->e7e23f5<!-- /claim -->, fetched on <!-- claim:retrieved-date -->2026-12-14<!-- /claim -->. fieryhenry, who maintains BCData, agreed on 2026-11-09 to automated fetches by git (D-57). The scheduled build asks Forgejo once a day whether it has moved, and a new version appears here only after its build passes every gate (D-68). The `_versions` table and each release's PROVENANCE.json name the exact commit. The older GitHub copy of BCData stopped at 14.7.0 (JP 15.0.0); earlier builds of this dataset used it.

**Which stages are in the tables?**
The map-based stage families, 18 in all, listed by their file code in docs/ID_SCHEME.md. The main chapters are not in yet. Star (crown) multipliers and stage restrictions are in `stage_maps` and `stage_restrictions` for the <!-- claim:links-jp-count -->10<!-- /claim --> families whose link to the game's map numbers is known. `stage_id` comes from the stage file name, for example `RS-000-00`.

**Where are the rarity names?**
In `units.rarity_label`: Normal, Special, Rare, Super Rare, Uber Super Rare and Legend Rare for codes 0 to 5, the same in every region. The game files hold two English label sets that differ for codes 4 and 5, and this dataset uses one label per code from them (D-81). Which word the game shows on each screen has not been checked in game (OQ-16).

**Can I use it for my bot or site?**
The code is Apache-2.0. The game data belongs to PONOS. Credit BCData and this repo, and keep the non-affiliation notice.

**I found a wrong value.**
Open a "Report a wrong value" issue with the game version, region, what you see, what this dataset shows, and a screenshot or exact steps. CONTRIBUTING.md explains what happens next.
