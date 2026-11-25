# SYNTHETIC_bcdata

Synthetic fixture in the folder layout of BCData (`<version><region>/DataLocal` and
`resLocal`). Every value and name here was made up to test the pipeline's
plumbing. None of it is game data, and the version numbers 0.1.0 and 0.1.1 are
not real game versions.

What it exercises:
- nyankoPictureBookData.csv: en has rows for units 0 and 1 only (2 and 3 forms), so unit 2
  takes the unitbuy fallback; jp has rows for all three
- unit 0: three raw rows but only two forms (picture book count 2, no true form evidence)
- unit 1: three forms (picture book count 3; true form evidence in unitbuy index 25), mini-wave, surge,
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
- t_unit.csv abilities: enemy 0 knockback and freeze; enemy 1 weaken, mini-wave (index 86 =
  1), wave immunity, burrow without limit (count -1), revive and star code 1; enemy 2 barrier,
  warp, surge, explosion, kamikaze (index 52 = 2), aku shield, counter-surge, explosion
  immunity and star code 3
- Map_option.csv: map number 1000 (family RS, collection 1, map 0) with 3 star levels, and
  map number 3000 (a collection no published family links to); 7777777 in index 9 is not
  published
- Stage_option.csv: three rules for map number 1000 (a map-wide rarity rule, a rule for
  stage 1 at star level 3 with deploy limit, first row only, cost range and group 1, and a
  rule for stage 0 at star level 1 with group 2), and one rule for map number 3000 with
  7777777 that must not be published
- Charagroup.csv: a deny group, an allow group, and a group of type 3 (UNKNOWN, not published)
- the first lines of Map_option.csv, Stage_option.csv and Charagroup.csv are the column-name
  rows of the real files (names only, no values), because the build checks each column's
  `raw_header` against them (D-63, D-69); en has the 17-cell Map_option.csv layout and jp the
  20-cell one
