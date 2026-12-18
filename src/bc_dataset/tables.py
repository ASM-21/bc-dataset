"""Table layout: column order, primary keys and foreign keys.

Clean tables take every column from the registry. The two metadata tables
(_columns and _versions) describe the build itself; their columns are defined
here and documented in their schemas.
"""

from __future__ import annotations

from dataclasses import dataclass

from .registry import Registry

SCHEMA_VERSION = "1.5.0"


@dataclass(frozen=True)
class Table:
    name: str
    title: str
    description: str
    primary_key: tuple[str, ...]
    foreign_keys: tuple[tuple[tuple[str, ...], str, tuple[str, ...]], ...] = ()


CLEAN_TABLES: tuple[Table, ...] = (
    Table("units", "Units",
          "One row per unit in a region's data: rarity, level caps, level growth and how many "
          "forms this dataset lists.",
          ("region", "unit_id")),
    Table("unit_forms", "Unit forms",
          "One row per unit and form that this dataset lists (see docs/ID_SCHEME.md for the rule).",
          ("region", "unit_id", "form"),
          ((("region", "unit_id"), "units", ("region", "unit_id")),)),
    Table("unit_form_stats", "Unit form stats",
          "Base stats per unit form at level 1, read from DataLocal/unitNNN.csv.",
          ("region", "unit_id", "form"),
          ((("region", "unit_id", "form"), "unit_forms", ("region", "unit_id", "form")),)),
    Table("unit_form_abilities", "Unit form abilities",
          "One row per unit form and ability, with the ability's parameters. Only abilities in "
          "the registry's abilities list appear.",
          ("region", "unit_id", "form", "ability"),
          ((("region", "unit_id", "form"), "unit_forms", ("region", "unit_id", "form")),)),
    Table("enemies", "Enemies",
          "One row per enemy in a region's data, with its trait flags.",
          ("region", "enemy_id")),
    Table("enemy_stats", "Enemy stats",
          "Base stats per enemy at 100% magnification, read from DataLocal/t_unit.csv.",
          ("region", "enemy_id"),
          ((("region", "enemy_id"), "enemies", ("region", "enemy_id")),)),
    Table("names", "Names",
          "Display names of unit forms, enemies and stages in the region's main language. Names "
          "only, no descriptions.",
          ("region", "lang", "entity_type", "unit_id", "form", "enemy_id", "stage_id")),
    Table("stages", "Stages",
          "One row per stage of the map-based stage families (not the main chapters), with the "
          "base data from the stage file's second line. See docs/ID_SCHEME.md for stage_id.",
          ("region", "stage_id")),
    Table("stage_spawns", "Stage spawns",
          "One row per enemy spawn line of a stage, in file order: which enemy, how many, when, "
          "at what magnification and under which triggers.",
          ("region", "stage_id", "line_index"),
          ((("region", "stage_id"), "stages", ("region", "stage_id")),
           (("region", "enemy_id"), "enemies", ("region", "enemy_id")))),
    Table("stage_families", "Stage families",
          "One row per published stage family, with battlecatsinfo's names for the stage group "
          "it pairs with (single-source; see docs/ID_SCHEME.md).",
          ("region", "stage_family")),
    Table("stage_maps", "Stage maps",
          "One row per map of a stage family whose link to the game's map numbers is known, with "
          "its star levels and the enemy magnification at each (Map_option.csv).",
          ("region", "stage_family", "map_index")),
    Table("stage_restrictions", "Stage restrictions",
          "One row per deployment rule in Stage_option.csv and stage it applies to: star level, "
          "rarity, deploy limit, lineup row, cost range and unit group. Several rules can apply "
          "to one stage; docs/ID_SCHEME.md says how they combine.",
          ("region", "stage_id", "rule_index"),
          ((("region", "stage_id"), "stages", ("region", "stage_id")),
           (("region", "unit_group_id"), "unit_groups", ("region", "unit_group_id")))),
    Table("unit_groups", "Unit groups",
          "One row per unit group of Charagroup.csv that a stage rule can name: an allow list or "
          "a deny list.",
          ("region", "unit_group_id")),
    Table("unit_group_members", "Unit group members",
          "One row per unit group and unit in it.",
          ("region", "unit_group_id", "unit_id"),
          ((("region", "unit_group_id"), "unit_groups", ("region", "unit_group_id")),
           (("region", "unit_id"), "units", ("region", "unit_id")))),
    Table("enemy_abilities", "Enemy abilities",
          "One row per enemy and ability or immunity, with the ability's parameters. Only "
          "abilities in the registry's enemy_abilities list appear.",
          ("region", "enemy_id", "ability"),
          ((("region", "enemy_id"), "enemies", ("region", "enemy_id")),)),
)

TABLE_BY_NAME = {t.name: t for t in CLEAN_TABLES}

KEY_ORDER = ("region", "game_version", "lang", "entity_type", "unit_group_id", "unit_id", "form",
             "enemy_id", "stage_family", "map_index", "stage_id", "line_index", "rule_index",
             "ability")

# Metadata tables: (name, dtype, unit, description, example)
COLUMNS_TABLE = (
    ("table", "string", None, "Clean table the column belongs to.", "unit_form_stats"),
    ("name", "string", None, "Column name in that table.", "hp"),
    ("raw_file", "string", None, "Raw file the column is read from; empty for derived columns.",
     "DataLocal/unitNNN.csv"),
    ("raw_index", "integer", None,
     "0-based index in a raw row of the file this build read; empty for derived columns. For a "
     "column with raw_header it is that name's cell in this build's own file (Map_option.csv's "
     "star cells are one cell later from game version 15.1.0 on).", 0),
    ("raw_header", "string", None,
     "Name of the cell in the first line of the raw file, for files whose first line names "
     "their cells (Map_option.csv, Stage_option.csv, Charagroup.csv); empty for other columns.",
     "星1倍率"),
    ("transform", "string", None,
     "How the raw value becomes the clean value: raw, x2, minus2, div4, flag, zero_null, "
     "star_level or derived.", "raw"),
    ("dtype", "string", None, "integer, boolean or string.", "integer"),
    ("unit", "string", None, "frames, seconds, cost, percent or none.", "none"),
    ("meaning", "string", None, "One sentence on what the column means.",
     "Hit points of the form at level 1."),
    ("higher_is_better", "string", None, "true, false, neutral or unknown.", "true"),
    ("status", "string", None,
     "Registry status: confirmed (two sources and a passing wiki sample) or single-source.",
     "single-source"),
    ("verification", "string", None,
     "Suite verification label: verified-in-game, cross-checked, single-source or unverified.",
     "cross-checked"),
    ("independence_unproven", "boolean", None,
     "True when the column is cross-checked but its two sources have not been shown to work "
     "independently (decision D-41). People read the label as cross-checked*.", True),
    ("verification_shown", "string", None,
     "The verification label as shown to people: cross-checked* when independence_unproven "
     "is true, otherwise the same as verification.", "cross-checked*"),
    ("source_paths", "string", None, "Source locations, separated by ' ; '.",
     "https://github.com/battlecatsultimate/BCU_java_util_common/blob/..."),
)
VERSIONS_TABLE = (
    ("region", "string", None, "Region code.", "en"),
    ("game_version", "string", None, "Game version of the source data.", "14.7.0"),
    ("table", "string", None, "Table name.", "units"),
    ("rows", "integer", None, "Number of rows in that table.", 830),
    ("csv_sha256", "string", None, "SHA-256 of the table's CSV file.",
     "0000000000000000000000000000000000000000000000000000000000000000"),
    ("source_name", "string", None, "Name of the upstream source.",
     "BCData (fieryhenry), GitHub copy"),
    ("source_repo", "string", None, "Upstream repository URL.",
     "https://github.com/fieryhenry/BCData"),
    ("source_commit", "string", None, "Upstream commit the data was read from.",
     "ce139aac2d644ecca895e90fc1151f8f1729ae74"),
    ("source_folder", "string", None, "Folder inside the upstream repository.", "14.7.0en"),
    ("retrieved_utc", "string", "utc", "When the upstream data was fetched, ISO 8601 UTC.",
     "2026-10-22T00:00:00Z"),
    ("builder_version", "string", None, "Version of bc-dataset that built the table.", "0.1.0"),
    ("schema_version", "string", None, "Schema version of the tables.", SCHEMA_VERSION),
)
META_TABLES = {
    "_columns": ("Column registry slice",
                 "Every column of the clean tables with its raw source, meaning, status and "
                 "source locations. Copied from registry/columns.yml.",
                 ("table", "name"), COLUMNS_TABLE),
    "_versions": ("Versions",
                  "What source version and commit each table of a build was made from, with "
                  "row counts and CSV hashes.",
                  ("region", "table"), VERSIONS_TABLE),
}
ALL_TABLE_NAMES = tuple(t.name for t in CLEAN_TABLES) + tuple(META_TABLES)


def column_order(registry: Registry, table: str) -> list[str]:
    """Primary key columns and game_version first, in KEY_ORDER; then registry order."""
    if table in META_TABLES:
        return [c[0] for c in META_TABLES[table][3]]
    names = [c.name for c in registry.table_columns(table)]
    pk = set(TABLE_BY_NAME[table].primary_key) | {"game_version"}
    keys = [k for k in KEY_ORDER if k in names and k in pk]
    return keys + [n for n in names if n not in keys]


def dtypes(registry: Registry, table: str) -> dict[str, str]:
    if table in META_TABLES:
        return {c[0]: c[1] for c in META_TABLES[table][3]}
    return {c.name: c.dtype for c in registry.table_columns(table)}


def nullable_columns(table: str) -> set[str]:
    """Columns that may be empty."""
    if table == "names":
        return {"unit_id", "form", "enemy_id", "stage_id"}
    if table == "stages":
        return {"enemy_base_enemy_id"}
    if table == "units":
        return {"rarity_label"}
    if table == "unit_form_abilities":
        return {"chance_pct", "duration_frames", "level", "value_pct", "threshold_pct",
                "distance_min", "distance_width"}
    if table == "stage_maps":
        return {"star_2_magnification_pct", "star_3_magnification_pct",
                "star_4_magnification_pct"}
    if table == "stage_restrictions":
        return {"star_level", "rarity_mask", "deploy_limit", "cost_min", "cost_max",
                "unit_group_id"}
    if table == "enemy_abilities":
        return set(ENEMY_ABILITY_PARAMS)
    if table == "_columns":
        return {"raw_file", "raw_index", "raw_header"}
    return set()


# Parameter columns of enemy_abilities, in table order (see registry enemy_abilities).
ENEMY_ABILITY_PARAMS = ("chance_pct", "duration_frames", "level", "value_pct", "threshold_pct",
                        "distance_min", "distance_width", "distance_max", "distance", "count",
                        "hit_points")
