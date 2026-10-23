# ID scheme

The IDs and key names below are the suite contract (CLAUDE.md section 8). Other suite tools join on exactly these names. Tests enforce primary key uniqueness and foreign keys on every build (`bc-dataset validate`, gate `keys`).

Sources are cited in registry/columns.yml under each key column. "BCU" is Battle Cats Ultimate (BCU_java_util_common at 8920447e) and "nyanko" is the data crate in Battle-Cats-Complete at 9597acbc. Both were read to learn the formats; nothing was copied. Only BCU and the battlecatsinfo value check count toward `cross-checked` (decision D-29); nyanko is cited for understanding.

## Keys

| Key | Type | Rule | Status |
|---|---|---|---|
| `region` | string | `en`, `jp`, `kr` or `tw`, from the BCData folder name (for example `14.7.0en`). | single-source (BCData layout) |
| `game_version` | string | The version part of the folder name, as written, for example `14.7.0`. Compare as integer tuples. | single-source |
| `unit_id` | integer | The number in the raw file name `unitNNN.csv` minus 1. The Cat, `unit001.csv`, is `unit_id` 0. | cross-checked: BCU reads unit folder N as unit N and file `unit` + N + 1; battlecatsinfo's id 0 is the Cat (decision D-6) |
| `form` | integer | Row k of `unitNNN.csv` is form k: 0 normal, 1 evolved, 2 true, 3 ultra. | single-source: BCU (form i reads row i); nyanko says the same ("each row describes one form in ascending order beginning with the normal form") but does not count (D-29) |
| `enemy_id` | integer | Row k of `t_unit.csv` after its 2 header lines. | single-source: BCU skips 2 lines; nyanko `HEADER_LINES = 2` agrees but does not count (D-29). The enemy value check against battlecatsinfo (100% on 750 enemies) uses this numbering. |
| `stage_id` | not defined | Stages are not in v1 (decision D-14). No `stage_id` is published, and no tool should invent one. | UNKNOWN (OQ-7) |

IDs never change across versions or regions. A region that lacks an ID simply has no row for it. Regional differences are rows with a different `region` value, never different IDs.

Note for people coming from other tools: some tools number units from 1 (for example bcplanner keys the Cat as 1). This dataset is 0-based.

## Primary and foreign keys

| Table | Primary key | Foreign key |
|---|---|---|
| `units` | region, unit_id | |
| `unit_forms` | region, unit_id, form | region, unit_id -> units |
| `unit_form_stats` | region, unit_id, form | region, unit_id, form -> unit_forms |
| `unit_form_abilities` | region, unit_id, form, ability | region, unit_id, form -> unit_forms |
| `enemies` | region, enemy_id | |
| `enemy_stats` | region, enemy_id | region, enemy_id -> enemies |
| `names` | region, lang, entity_type, unit_id, form, enemy_id | unit names -> unit_forms; enemy names -> enemies |

`names` uses empty `unit_id` and `form` for enemy names and an empty `enemy_id` for unit names.

## Which forms are listed (`units.form_count`)

Most raw unit files hold 3 rows whether or not the unit has a true form (Stage 1, OQ-5). Publishing every row would show forms that do not exist. Neither source gives a single field for the form count: BCU counts the unit's animation folders, which BCData does not include, and nyanko takes every row. So this dataset lists forms by a derived rule:

1. Form 0 is listed when the file has a row. Form 1 is listed when it has a second row.
2. Form 2 (true) is listed when the file has a third row and either unitbuy.csv shows true form evidence (index 23 is not 0, or index 25 or 20 is not -1; both BCU and nyanko read these as true form fields) or the region's name file has a real third name (name rules in the section "Names" below).
3. Form 3 (ultra) is listed when form 2 is listed, the file has a fourth row, and either unitbuy.csv shows ultra form evidence (index 24 is not 0 or index 26 is not -1) or the region's name file has a real fourth name.

The rule agrees with battlecatsinfo's form counts on <!-- claim:xcheck-en-units-form_count -->810 of 830<!-- /claim --> EN units (registry/checks/battlecatsinfo_crosscheck.yml lists the rest). battlecatsinfo is built from a newer game version, so most disagreements look like forms added after 14.7.0, but that is not verified. Because the rule uses each region's own names, one unit can list a different number of forms in different regions; those cases are in registry/regional_differences.yml.

<!-- caveat:form-count-rule -->`form_count` is derived by the rule above, not read from one raw field. A form that exists in the game but has no evidence in unitbuy.csv and no name in the region's file would be missing, and a placeholder row with a real-looking name would be listed. The form counts need the human check in docs/HUMAN_VERIFICATION.md.

## Names

A unit form's name is the first field of its row in `Unit_Explanation<N>_<lang>.csv`. It is left out (no `names` row) when it is empty, digit-only or a placeholder, when it is the same as the previous form's name, or when it equals the previous row's first description field. The repeated-name rule is stricter than nyanko's: nyanko drops a repeated name only when the descriptions also match. Andrew kept the stricter rule on 2026-10-23 (decision D-31).

## Form labels

`unit_forms.form_label` is `normal`, `evolved`, `true` or `ultra` for forms 0 to 3. Source: nyanko's note "indexed by form (0 = Normal, 1 = Evolved, 2 = True, 3 = Ultra)"; BCU uses the folder suffixes f, c, s, u in the same order. These are plain labels, not in-game text.

## Rarity codes

`units.rarity_code` is the raw code from unitbuy.csv index 13 (BCU and nyanko agree on the index). No source in reach gives English names for the codes. battlecatsinfo's `data/units_scheme.json` (MIT, commit 4baf8c1b, line 2) lists six labels in code order, in Traditional Chinese: 基本, EX, 稀有, 激稀有, 超激稀有, 傳説稀有 (codes 0 to 5). That mapping is single-source and is not used in any table. The English names are UNKNOWN here (OQ-16).

## Ability keys

`unit_form_abilities.ability` takes one of the <!-- claim:ability-count -->47<!-- /claim --> keys in the `abilities` list of registry/columns.yml. Each key is a label chosen for this dataset, with the raw index, presence rule and sources next to it. Keys are stable: a key is never reused for a different meaning.
