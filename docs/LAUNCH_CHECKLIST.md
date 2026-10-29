# Launch checklist

What Andrew does by hand when the repo is ready to go public (CLAUDE.md section 6). Draft only: nothing here is posted by an AI session. The Stage 3 audit comes first.

## Repo settings

- Description (under 160 characters): `Clean, documented Battle Cats data tables (units, enemies, names) as CSV, Parquet and JSON for EN, JP, KR and TW. Every column explained and sourced.`
- Topics: `battle-cats`, `the-battle-cats`, `nyanko-daisensou`, `ponos`, `dataset`, `csv`, `parquet`, `game-data`, `data-dictionary`.
- Social preview: upload `.github/social-preview.png` (Settings, General, Social preview).
- Labels: `wrong-value`, `column-meaning` and `pipeline-failure` (issue forms and workflows use them; GitHub does not create missing labels).
- Repository variable `BC_DATASET_PUBLISH`: leave unset until the coordination below is done (decision D-3).
- Actions: the build workflow pushes to the default branch with `contents: write`. If branch protection is on, allow `github-actions[bot]` to push, or the workflow cannot commit.

## Before announcing

- Tell fieryhenry (BCData) about the dataset and ask how it may fetch from the Forgejo copy, if at all (D-2, D-3, docs/HUMAN_VERIFICATION.md step 11). Only then publish releases.
- Tell the battlecatsinfo maintainers that their tables are used as a value cross-check and are credited (D-10).
- Optionally tell the Battle Cats Ultimate and Battle-Cats-Complete (nyanko) maintainers that their parsers are cited line by line.
- Make sure at least steps 1 and 2 of docs/HUMAN_VERIFICATION.md are recorded, so some columns are `confirmed`.

## Where to announce

- r/battlecats
- the Miraheze wiki's community pages
- Battle Cats Discord servers with a data or tools channel

## Draft announcement

> bc-dataset: Battle Cats data tables for spreadsheets and code
>
> I made a free, open dataset of Battle Cats unit, form, ability and enemy stats as CSV, Parquet and JSON, for EN, JP, KR and TW. Every column has a plain-language meaning, its sources and a verification status, and IDs are documented. It is built from fieryhenry's BCData, with column meanings checked against Battle Cats Ultimate and nyanko, and values compared with battlecatsinfo. No images or descriptions, names and numbers only. Some values still need wiki checks, and there is a short list of steps if you would like to help. Feedback and "this value is wrong" reports are very welcome.
>
> Unofficial fan project, not affiliated with PONOS.
