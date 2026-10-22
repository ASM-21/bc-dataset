# Golden cases

One YAML file per human observation, named `<region>-<table>-<key>-<column>.yml`,
for example `en-unit_form_stats-0-0-hp.yml`. The format is
schemas/golden_case.schema.json. How to make one: docs/HUMAN_VERIFICATION.md.

`make test` checks every case against the committed samples when its row is in
them. A case for a row outside the samples is checked by a maintainer with
`bc-dataset golden --out <build folder>` after a full build.
