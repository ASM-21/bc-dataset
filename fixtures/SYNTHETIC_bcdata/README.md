# SYNTHETIC_bcdata

Synthetic fixture in the folder layout of BCData (`<version><region>/DataLocal` and
`resLocal`). Every value and name here was made up to test the pipeline's
plumbing. None of it is game data, and the version numbers 0.1.0 and 0.1.1 are
not real game versions.

What it exercises:
- unit 0: three raw rows but only two forms (no true form evidence, empty third name)
- unit 1: three forms (true form evidence in unitbuy index 25), mini-wave, surge,
  strengthen, wave immunity, multi-hit and a negative long-distance width
- unit 2: one short row, so missing cells read as 0
- t_unit.csv: two header lines and three enemies
- Enemyname.tsv: an empty line (dropped) and a name with no stats row (dropped)
- jp folder: "," separated explanation files
- the value 7777777 sits in raw indices 14 and 118 of unit 0, form 0, which no
  column publishes; a test checks it never reaches an output
