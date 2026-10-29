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
The rule that decides which forms to list uses each region's own names (docs/ID_SCHEME.md). A third form name that exists in one region but not another changes the count. These cases are listed in registry/regional_differences.yml.

**Why is the data from 14.7.0 when the game is newer?**
The GitHub copy of BCData stopped updating in late 2025. The live copy is on another host (Forgejo). Its robots.txt disallows the web paths for raw files and downloads, though not git fetches, and its maintainer has not been asked yet, so it is not used until Andrew decides (D-2, D-38).

**Which stages are in the tables?**
The map-based stage families, 18 in all, listed by their file code in docs/ID_SCHEME.md. The main chapters are not in yet, and neither are star or crown multipliers and stage restrictions. `stage_id` comes from the stage file name, for example `RS-000-00`.

**Why are there no rarity names, only codes?**
The game files hold two different sets of rarity labels, and no second source says which set the game shows. Until someone checks in game, only `rarity_code` is published (OQ-16).

**Can I use it for my bot or site?**
The code is Apache-2.0. The game data belongs to PONOS. Credit BCData and this repo, and keep the non-affiliation notice.

**I found a wrong value.**
Open a "Report a wrong value" issue with the game version, region, what you see, what this dataset shows, and a screenshot or exact steps. CONTRIBUTING.md explains what happens next.
