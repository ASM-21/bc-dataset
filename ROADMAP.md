# Roadmap

Short on purpose. Scope grows only after the current version is accurate and
passes its audit.

## Now

- Stage 3 independent audit of v1, including the stage tables added in the
  increment (stages, stage_spawns, stage names), which have only had the
  5-record self-check.
- Human checks in docs/HUMAN_VERIFICATION.md, starting with the wiki samples
  that turn columns from single-source into confirmed.
- Andrew asks fieryhenry about fetching BCData from Forgejo (on hold by his
  choice), then decides on publishing releases (D-2, D-3).

## Next (v1.1)

- Main chapter stages, star or crown multipliers and stage restrictions
  (the restrictions need the game's numeric map IDs, OQ-24).
- Talents, combos, treasure effects, drop tables and banner contents (spec
  section 4).
- Enemy abilities (enemy raw indices that BCU and nyanko both map).
- Names in the extra EN-build languages (de, es, fr, it, th).
- A frictionless Table Schema descriptor per table (spec stretch item).

## Later

- Attack animation length per form, asked for by bc-calc, only if a public,
  licensed source of animation lengths is found (OQ-15, D-22).
- Rarity names, once an in-game check settles which label set the game shows
  (OQ-16), and a Cat Guide flag once its raw field is sourced (OQ-23).

## Not planned

- Anything CLAUDE.md section 3 rules out: save editing, account access, game
  assets, raw game files, hosting or paid services.
