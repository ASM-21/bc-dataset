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
- stageRS000_00.csv: a spawn line after the terminating "0," line (ignored), the
  magnification swap rule (trigger 150 with magnification 100), the enemy-base
  line (stage line index 6 = 4, so enemy 2), raw index 12 = 1, an attack
  magnification, a cat-deaths trigger, an attack magnification of 0 (falls back
  to the hit point magnification) and a 9-field line (magnification 100)
- stageRS000_01.csv: a timed stage (time limit 2), where a trigger of 500 is not swapped
- stageDM000_00.csv: a family that is not published
- StageName_RS_en.csv: two stage names, then the end marker ＠
- the jp folder holds the same stage files, and a "," separated StageName_RS_ja.csv
