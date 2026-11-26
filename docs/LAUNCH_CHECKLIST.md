# Launch checklist

What Andrew does by hand when the repo is ready to go public (CLAUDE.md section 6). Draft only: nothing here is posted by an AI session. The Stage 3 audit comes first.

## Repo settings

- Description (under 160 characters, the spec's wording): `Clean, documented Battle Cats data tables (units, enemies, stages) as CSV, Parquet and JSON for EN, JP, KR and TW. Every column explained and sourced.`
- Topics: `battle-cats`, `the-battle-cats`, `nyanko-daisensou`, `ponos`, `dataset`, `csv`, `parquet`, `game-data`, `data-dictionary`.
- Social preview: upload `.github/social-preview.png` (Settings, General, Social preview).
- Labels: `wrong-value`, `column-meaning` and `pipeline-failure` (issue forms and workflows use them; GitHub does not create missing labels).
- Repository variable `BC_DATASET_PUBLISH`: leave unset until the coordination below is done (decision D-3).

## Releases

- Andrew chose a fresh build at launch, not the four zips handed to the sibling tools (2026-11-25, D-72). Follow docs/FIRST_RUN_CHECKLIST.md item 15: one run of `build` with "force" and "require_same_tables".
- The fresh build's tables must equal the handed-over zips' tables, table by table (same game version, rows and CSV SHA-256; data/handover holds the reference). PROVENANCE.json and the metadata that D-69 changed (`_columns`) are not compared.
- If they differ, the run stops before it publishes anything. Stop there and report the differences; do not publish.
- Until that first release exists, no other run publishes, even with `BC_DATASET_PUBLISH` set (audit 5), so a scheduled run between setting the variable and the launch run cannot make the first release.
- Actions: the build workflow pushes to the default branch with `contents: write`. If branch protection is on, allow `github-actions[bot]` to push, or the workflow cannot commit.

## Before announcing

- fieryhenry (BCData): done. He agreed on 2026-11-09 to automated fetches from his Forgejo and to published derived tables with credit (D-57). Before announcing, send him the links to the first releases, as the optional thank-you message promised.
- battlecatsinfo: done. Its main developer answered on issue 50 (D-53); their tables are used as a consistency check, not a second source, and are credited as battlecatsinfo (中文網). The issue can be closed with a short thank-you.
- Optionally tell the Battle Cats Ultimate and Battle-Cats-Complete (nyanko) maintainers that their parsers are cited line by line.
- Steps 1 and 2 of docs/HUMAN_VERIFICATION.md are recorded (2026-11-06), but they make columns `cross-checked*`, not `confirmed`: `confirmed` also needs a second source whose independence from BCU is shown, which none has yet (D-54). Say so in the announcement rather than implying confirmed values.

## Where to announce

- r/battlecats
- the Miraheze wiki's community pages
- Battle Cats Discord servers with a data or tools channel

## Draft announcement

> bc-dataset: Battle Cats data tables for spreadsheets and code
>
> I made an open dataset of Battle Cats unit, enemy and stage tables as CSV, Parquet and JSON, for EN, JP, KR and TW. Every column has a plain-language meaning, its sources and a verification status, and IDs are documented. Game data sourced from BCData, hosted by fieryhenry; column meanings come from Battle Cats Ultimate, and values are compared with battlecatsinfo as a consistency check. No images or descriptions, names and numbers only. Some values still need wiki checks, and there is a short list of steps if you would like to help. Feedback and "this value is wrong" reports are very welcome.
>
> Unofficial fan project, not affiliated with PONOS.
