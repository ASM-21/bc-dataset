# Roadmap

Short on purpose. Scope grows only after the current version is accurate and
passes its audit.

## Now

- Stage 3 independent audit of v1 (units, unit_forms, unit_form_stats,
  unit_form_abilities, enemies, enemy_stats, names).
- Human checks in docs/HUMAN_VERIFICATION.md, starting with the wiki samples
  that turn columns from single-source into confirmed.
- Andrew asks fieryhenry about fetching BCData from Forgejo, then decides on
  publishing releases (D-2, D-3).

## Next (v1.1)

- `stages` and `stage_spawns`, once `stage_id` is settled from two sources
  (OQ-7, OQ-8; D-14).
- Talents, combos, treasure effects, drop tables and banner contents (spec
  section 4).
- Enemy abilities (enemy raw indices that BCU and nyanko both map).
- Names in the extra EN-build languages (de, es, fr, it, th).
- A frictionless Table Schema descriptor per table (spec stretch item).

## Later

- Attack animation length per form, asked for by bc-calc, only if a public,
  licensed source of animation lengths is found (OQ-15, D-22).
- English rarity names, once sourced (OQ-16).

## Not planned

- Anything CLAUDE.md section 3 rules out: save editing, account access, game
  assets, raw game files, hosting or paid services.
