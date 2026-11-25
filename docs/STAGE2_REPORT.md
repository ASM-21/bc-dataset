# Stage 2 report: bc-dataset

Date: 2026-10-22. Stage 2 (build) after Andrew's decisions of 2026-10-21 (docs/DECISIONS.md D-13). **The Stage 3 audit has not been run.** The 5-record self-check in docs/SELF_CHECK.md is not the audit.

## What was built

- A pipeline (`bc-dataset`, src/bc_dataset/) that reads BCData version folders and writes seven clean tables plus two metadata tables as CSV, Parquet and JSON, validates them with fail-closed gates, and packages one deterministic zip per region and game version with SHA256SUMS and LATEST.json. Publishing is off (D-3).
- The column registry registry/columns.yml, with a quoted, line-linked BCU and nyanko source for every raw index, and a value cross-check against battlecatsinfo in registry/checks/.
- A build workflow that checks the BCData GitHub copy twice a day and commits only when outputs changed.
- Real outputs from the BCData GitHub copy at ce139aac (en, kr, tw 14.7.0; jp 15.0.0): samples/, data/state/ and LATEST.json. Since D-68 (2026-11-15, redone 2026-11-19) the committed outputs are the live build from Forgejo (en, kr, tw <!-- claim:version-en -->15.6.1<!-- /claim -->; jp <!-- claim:version-jp -->15.7.2<!-- /claim -->), and the figures inside claim markers in this report follow the current build.

One command, from a clone: `make verify` (fixtures and committed outputs only). To rebuild the real tables, see docs/MAINTAINING.md.

## Columns per group

Status is the spec label (confirmed needs the wiki sample check). Verification is the suite label. Counts include key columns.

| Group | confirmed | single-source (status) | cross-checked | cross-checked\* | single-source (verification) |
|---|---|---|---|---|---|
| units | <!-- claim:table-units-status-confirmed -->0<!-- /claim --> | <!-- claim:table-units-status-single-source -->28<!-- /claim --> | <!-- claim:table-units-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-units-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-units-verification-single-source -->28<!-- /claim --> |
| unit_forms | <!-- claim:table-unit_forms-status-confirmed -->0<!-- /claim --> | <!-- claim:table-unit_forms-status-single-source -->5<!-- /claim --> | <!-- claim:table-unit_forms-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-unit_forms-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-unit_forms-verification-single-source -->5<!-- /claim --> |
| unit_form_stats | <!-- claim:table-unit_form_stats-status-confirmed -->0<!-- /claim --> | <!-- claim:table-unit_form_stats-status-single-source -->30<!-- /claim --> | <!-- claim:table-unit_form_stats-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-unit_form_stats-verification-cross-checked-star -->9<!-- /claim --> | <!-- claim:table-unit_form_stats-verification-single-source -->21<!-- /claim --> |
| unit_form_abilities (generic columns) | <!-- claim:table-unit_form_abilities-status-confirmed -->0<!-- /claim --> | <!-- claim:table-unit_form_abilities-status-single-source -->12<!-- /claim --> | <!-- claim:table-unit_form_abilities-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-unit_form_abilities-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-unit_form_abilities-verification-single-source -->12<!-- /claim --> |
| abilities list | <!-- claim:table-abilities-status-confirmed -->0<!-- /claim --> | <!-- claim:table-abilities-status-single-source -->47<!-- /claim --> | <!-- claim:table-abilities-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-abilities-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-abilities-verification-single-source -->47<!-- /claim --> |
| enemies | <!-- claim:table-enemies-status-confirmed -->0<!-- /claim --> | <!-- claim:table-enemies-status-single-source -->20<!-- /claim --> | <!-- claim:table-enemies-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-enemies-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-enemies-verification-single-source -->20<!-- /claim --> |
| enemy_stats | <!-- claim:table-enemy_stats-status-confirmed -->0<!-- /claim --> | <!-- claim:table-enemy_stats-status-single-source -->18<!-- /claim --> | <!-- claim:table-enemy_stats-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-enemy_stats-verification-cross-checked-star -->7<!-- /claim --> | <!-- claim:table-enemy_stats-verification-single-source -->11<!-- /claim --> |
| names | <!-- claim:table-names-status-confirmed -->0<!-- /claim --> | <!-- claim:table-names-status-single-source -->9<!-- /claim --> | <!-- claim:table-names-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-names-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-names-verification-single-source -->9<!-- /claim --> |

Unknown raw columns, never published (D-4), listed by index in the registry: unitNNN.csv <!-- claim:notpub-unit -->30<!-- /claim -->, t_unit.csv <!-- claim:notpub-tunit -->22<!-- /claim -->, unitbuy.csv <!-- claim:notpub-unitbuy -->60<!-- /claim --> indices (some of these have meanings in BCU or nyanko that v1 did not review).

## Spec acceptance criteria

| # | Criterion | Met? |
|---|---|---|
| 1 | `make verify` passes from a fresh clone using fixtures only | Yes. Checked on a fresh local clone on 2026-10-22. It also checks the committed real outputs, which are files in the repo. |
| 2 | Every clean column has a registry entry with sources and a status; the data dictionary is generated from it | Yes (registry -> schemas -> docs/DATA_DICTIONARY.md; tests/test_registry.py) |
| 3 | No raw unmapped numeric columns are published | Yes (registry coverage gate; leak test with a marker value) |
| 4 | Output is deterministic and hash-verified | Yes on one machine (two builds byte-identical; SHA256SUMS; bcds.py checks the hash). Byte equality on the Actions runner is a first-run check. |
| 5 | The release workflow runs against fixtures in a dry-run mode and produces the expected assets locally | Yes for the release step: `make fixtures-run` (and tests) build, validate and package the fixtures. The workflow file itself runs against the mirror and has not run in Actions yet. |
| 6 | Every README number is produced by `make claims` | Yes for counts and versions; example outputs are checked by `make examples`. |
| 7 | The final report lists, per column group, confirmed, single-source and unknown counts | Yes, the table above. |

Not met from the v1 scope at that time: `stages` and `stage_spawns` (deferred, D-14; built in the increment below) and attack animation length for bc-calc (unsourced, D-22).

## What could not be verified, and why

- No wiki sample check: battlecats.miraheze.org is blocked from the build environment. So no column is `confirmed`.
- No in-game check: no golden cases exist.
- Live upstream: Forgejo is blocked here and is off by decision (D-2). Data is from the stale GitHub copy.
- Form counts rest on a derived rule (docs/ID_SCHEME.md); differences with battlecatsinfo are unexplained beyond the likely version gap.
- Regional differences between en, kr and tw 14.7.0 (26 listed entries then; <!-- claim:regional-difference-count -->16<!-- /claim --> since D-70, which removed the ones the 15.6.1 data no longer has) are unexplained (OQ-17, OQ-18).

## Top human tasks (by impact)

1. Wiki sample of 10 units and 10 enemies (docs/HUMAN_VERIFICATION.md steps 1, 2).
2. Ask fieryhenry about Forgejo access and publishing; read its robots.txt (now step 11; robots.txt read on 2026-10-22, D-38).
3. Check form counts for the disagreeing units (step 3).
4. One in-game or wiki check per ability (step 6).
5. Displayed cost against `cost_eoc1_raw` (step 5).

## Decisions needed from Andrew

- When to turn on publishing (`BC_DATASET_PUBLISH`), after telling fieryhenry (D-3).
- Whether to accept the deferral of stages (D-14) and of attack animation length (D-22, which bc-calc asked for).

## Name collision

No repo named bc-dataset was found in Stage 1; the check was partial because GitHub search was unavailable. Kept as decided (D-9, D-13).

## Increment (2026-10-23 to 2026-10-30)

Run on Andrew's instruction of 2026-10-22 to build everything in the v1 spec. **The audit of this increment has not been run.** The 5-record self-check of the new tables (docs/SELF_CHECK.md) is not the audit.

### 1. What was built and how to run it

- `stages` and `stage_spawns` for the 18 map-based stage families, with `stage_id` = `<family>-<map>-<stage>` from the stage file name (OQ-7 and OQ-8 settled; docs/ID_SCHEME.md, "Stages"), and stage names in `names`. Table schema 1.1.0, additive: existing columns, IDs and rows are unchanged.
- Rows (EN): stages <!-- claim:rows-en-stages -->5,473<!-- /claim -->, stage_spawns <!-- claim:rows-en-stage_spawns -->54,013<!-- /claim -->; JP: stages <!-- claim:rows-jp-stages -->5,506<!-- /claim -->, stage_spawns <!-- claim:rows-jp-stage_spawns -->54,256<!-- /claim -->.
- One recorded source rule, `verification_rule` in registry/columns.yml: only BCU and the battlecatsinfo value check count toward `cross-checked`; nyanko does not (D-29). The loader refuses labels above the rule.
- Stage cross-check against battlecatsinfo's `stage.tsv` (registry/checks/battlecatsinfo_stage_crosscheck.yml).
- Audit fixes with tests: m5 (raw format errors name the file), m9 (golden CLI summary), m10 (fixtures dry-run job in build.yml). Golden cases compare only with tables of the same version and region (m8, D-37).
- Run: `make verify` from a clone. Rebuild the real tables: docs/MAINTAINING.md.

### 2. Status counts (all columns and abilities)

verified-in-game <!-- claim:verification-verified-in-game -->0<!-- /claim -->, cross-checked <!-- claim:verification-cross-checked -->0<!-- /claim -->, cross-checked\* <!-- claim:verification-cross-checked-star -->20<!-- /claim -->, single-source <!-- claim:verification-single-source -->262<!-- /claim -->, unverified <!-- claim:verification-unverified -->0<!-- /claim -->. Registry status confirmed <!-- claim:status-confirmed -->0<!-- /claim -->.

| Group | confirmed | single-source (status) | cross-checked | cross-checked\* | single-source (verification) |
|---|---|---|---|---|---|
| stages | <!-- claim:table-stages-status-confirmed -->0<!-- /claim --> | <!-- claim:table-stages-status-single-source -->11<!-- /claim --> | <!-- claim:table-stages-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-stages-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-stages-verification-single-source -->11<!-- /claim --> |
| stage_spawns | <!-- claim:table-stage_spawns-status-confirmed -->0<!-- /claim --> | <!-- claim:table-stage_spawns-status-single-source -->18<!-- /claim --> | <!-- claim:table-stage_spawns-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-stage_spawns-verification-cross-checked-star -->4<!-- /claim --> | <!-- claim:table-stage_spawns-verification-single-source -->14<!-- /claim --> |

The table "Columns per group" above is regenerated from the same registry, so its counts already reflect D-29.

Stage features represented: enemy, count, first spawn and respawn timing, base hit point trigger, cat-deaths trigger, boss flags (boss and boss with shockwave), per-line hit point and attack magnification, enemy base hit points, field width, most enemies at once, the enemy standing in for the base (all cross-checked\*); time limit, lane layers and the "first spawn counts from the trigger" flag (single-source). Not represented: star or crown magnification, restrictions (rarity, cost, deploy limits), boss guard, score values, main chapter stages and the DM family (docs/ID_SCHEME.md lists the reasons).

### 3. Not verified, and why

- No wiki or in-game check of any stage value: the wiki is blocked here (HUMAN_VERIFICATION step 4).
- The game's numeric map IDs, and with them stage restrictions: only one counted source plus a name match (D-33, OQ-24).
- `in_cat_guide` (bc-checklist Q13): no source states what the raw field means (D-35, OQ-23).
- Rarity names (bc-checklist Q14): two label sets in the game files disagree and no second source settles which is shown (D-36, OQ-16). Codes only.
- Data is still the stale BCData GitHub copy; golden checks of today's game wait for current data (D-37).

### 4. Top five human tasks

1. Wiki sample of 10 units and 10 enemies (HUMAN_VERIFICATION steps 1, 2).
2. Wiki check of 5 stages (step 4).
3. Rarity word shown in game for codes 4 and 5 (step 12) and Cat Guide membership of three units (step 13).
4. Form counts for disagreeing units (step 3).
5. One in-game or wiki check per ability (step 7).

### 5. Decisions needed from Andrew

- Forgejo access (D-2): robots.txt is now read exactly (D-38); asking fieryhenry stays on hold by his choice, and the live fetch stays off.
- Publishing releases (D-3), unchanged.
- Settled on 2026-10-23 and logged: nyanko not counted (D-29), form-count rule kept (D-30), stricter duplicate-name rule kept (D-31).

### 6. Name collision

Unchanged from Stage 1: no collision found for bc-dataset (partial check).

### 7. Audit

The audit of this increment has not been run. Remaining audit minor findings and their disposition: D-39.

## Increment 2 (2026-11-02)

Update, 2026-11-05: the labels below were recounted after battlecatsinfo said its formulas were mostly referenced from BCU (decision D-53). Its agreement is now a consistency check, not a second source, so every former cross-checked\* entry is single-source; the claim markers show the current counts, while the prose keeps the wording of 2026-11-02.

Run on Andrew's decision of 2026-11-02 (bc-counters gate 1). **The audit of this increment has not been run.** The 5-record self-check of the new fields (docs/SELF_CHECK.md, "Increment 2") is not the audit.

### 1. What was built and how to run it

- Tables `stage_restrictions`, `unit_groups` and `unit_group_members` (Stage_option.csv and Charagroup.csv), `stage_maps` (star levels from Map_option.csv), `stage_families` (labels) and `enemy_abilities` (t_unit.csv), and the column `enemies.star_code`. Table schema 1.3.0, additive: existing columns, IDs and rows are unchanged. Decisions D-43 to D-51.
- Rows (EN): stage_restrictions <!-- claim:rows-en-stage_restrictions -->1,417<!-- /claim -->, stage_maps <!-- claim:rows-en-stage_maps -->1,135<!-- /claim -->, unit_groups <!-- claim:rows-en-unit_groups -->9<!-- /claim -->, unit_group_members <!-- claim:rows-en-unit_group_members -->33<!-- /claim -->, enemy_abilities <!-- claim:rows-en-enemy_abilities -->1,014<!-- /claim -->, stage_families <!-- claim:rows-en-stage_families -->18<!-- /claim -->.
- The link from a stage family to the game's map numbers holds for <!-- claim:links-jp-count -->10<!-- /claim --> families by a recorded rule over battlecatsinfo's map rows (D-44); restrictions and star levels cover those families, which hold every Stage_option.csv rule outside the main chapters (EN <!-- claim:optionrules-en-rules_linked -->306<!-- /claim --> of <!-- claim:optionrules-en-rules -->579<!-- /claim --> rules; the other <!-- claim:optionrules-en-not_linked -->273<!-- /claim --> are main-chapter rules).
- Cross-check against battlecatsinfo extended to the new fields, gates for the new keys, and tests in tests/test_stage_options.py.
- Run: `make verify` from a clone. Rebuild and cross-check: docs/MAINTAINING.md.

### 2. Status counts (all columns, unit abilities and enemy abilities)

verified-in-game <!-- claim:verification-verified-in-game -->0<!-- /claim -->, cross-checked <!-- claim:verification-cross-checked -->0<!-- /claim -->, cross-checked\* <!-- claim:verification-cross-checked-star -->20<!-- /claim -->, single-source <!-- claim:verification-single-source -->262<!-- /claim -->, unverified <!-- claim:verification-unverified -->0<!-- /claim -->. Registry status confirmed <!-- claim:status-confirmed -->0<!-- /claim -->.

| Group | confirmed | single-source (status) | cross-checked | cross-checked\* | single-source (verification) |
|---|---|---|---|---|---|
| stage_families (columns) | <!-- claim:table-stage_families-status-confirmed -->0<!-- /claim --> | <!-- claim:table-stage_families-status-single-source -->5<!-- /claim --> | <!-- claim:table-stage_families-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-stage_families-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-stage_families-verification-single-source -->5<!-- /claim --> |
| stage_maps (columns) | <!-- claim:table-stage_maps-status-confirmed -->0<!-- /claim --> | <!-- claim:table-stage_maps-status-single-source -->9<!-- /claim --> | <!-- claim:table-stage_maps-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-stage_maps-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-stage_maps-verification-single-source -->9<!-- /claim --> |
| stage_restrictions (columns) | <!-- claim:table-stage_restrictions-status-confirmed -->0<!-- /claim --> | <!-- claim:table-stage_restrictions-status-single-source -->12<!-- /claim --> | <!-- claim:table-stage_restrictions-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-stage_restrictions-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-stage_restrictions-verification-single-source -->12<!-- /claim --> |
| unit_groups (columns) | <!-- claim:table-unit_groups-status-confirmed -->0<!-- /claim --> | <!-- claim:table-unit_groups-status-single-source -->4<!-- /claim --> | <!-- claim:table-unit_groups-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-unit_groups-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-unit_groups-verification-single-source -->4<!-- /claim --> |
| unit_group_members (columns) | <!-- claim:table-unit_group_members-status-confirmed -->0<!-- /claim --> | <!-- claim:table-unit_group_members-status-single-source -->4<!-- /claim --> | <!-- claim:table-unit_group_members-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-unit_group_members-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-unit_group_members-verification-single-source -->4<!-- /claim --> |
| enemy_abilities (columns) | <!-- claim:table-enemy_abilities-status-confirmed -->0<!-- /claim --> | <!-- claim:table-enemy_abilities-status-single-source -->15<!-- /claim --> | <!-- claim:table-enemy_abilities-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-enemy_abilities-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-enemy_abilities-verification-single-source -->15<!-- /claim --> |
| enemy abilities (list entries) | <!-- claim:table-enemy_ability_list-status-confirmed -->0<!-- /claim --> | <!-- claim:table-enemy_ability_list-status-single-source -->35<!-- /claim --> | <!-- claim:table-enemy_ability_list-verification-cross-checked -->0<!-- /claim --> | <!-- claim:table-enemy_ability_list-verification-cross-checked-star -->0<!-- /claim --> | <!-- claim:table-enemy_ability_list-verification-single-source -->35<!-- /claim --> |

### 3. Not verified, and why

- The family to map-number link is single-source (battlecatsinfo values only; BCU's collection table uses its own folder codes). Nine families have no link (OQ-27), so no star levels.
- How star levels act on enemy-base lines and castle hit points: the two sources disagree (OQ-28); only spawn lines are described.
- Charagroup.csv group type 3 (OQ-29), names for `star_code` 2 to 4 (OQ-30), and whether `deploy_limit` counts units on the field or deployed in total (OQ-31).
- The delay ability and villain trait: no cells or no second reading in these files (D-47).
- No wiki or in-game check of any new value: the wiki is blocked here (HUMAN_VERIFICATION steps 15 to 18).

### 4. Top five human tasks

1. Restriction text of two stages against `stage_restrictions` (HUMAN_VERIFICATION step 15); this also tests the map-number link.
2. Star magnifications of one 4-star map, and whether the base and castle change (step 16, OQ-28).
3. Five enemy abilities against the wiki (step 17).
4. The wiki samples of steps 1, 2 and 4, still open.
5. Names of star codes 2 to 4 (step 18).

### 5. Decisions needed from Andrew

- Whether a single-source link (D-44) is enough to key bc-counters' restriction logic, or bc-counters should show these rules as single-source until step 15 is recorded. Default taken here: publish, with the label and caveat `map-link-single-source`.
- D-45: one citation of BCU at c84cc611 (not 8920447e) for the Map_option.csv star cells, because BCU's newer reading does not fit these files.
- Unchanged: Forgejo access (D-2) and publishing releases (D-3, still off).

### 6. Name collision

Unchanged from Stage 1: no collision found for bc-dataset (partial check).

### 7. Audit

The audit of this increment has not been run.
