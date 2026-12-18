"""Generate schemas/<table>.schema.json for every output table from the registry.

The schema describes the JSON form of a table (an envelope with a rows list).
CSV and Parquet hold the same rows and columns. The data dictionary
(docs/DATA_DICTIONARY.md) is then generated from these schemas by
tools/data_dictionary.py, so the chain is registry -> schemas -> dictionary.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .registry import Registry
from .tables import CLEAN_TABLES, META_TABLES, SCHEMA_VERSION, column_order, nullable_columns

UNIT_MAP = {"frames": "frames", "percent": "pct", "cost": "cost", "seconds": "sec", "none": None}
JSON_TYPES = {"integer": "integer", "boolean": "boolean", "string": "string"}
STRING_EXAMPLES = {"region": "en", "game_version": "14.7.0", "lang": "en",
                   "entity_type": "unit_form", "form_label": "normal", "ability": "freeze",
                   "first_seen_version": "14.7.0", "name": "(a display name)",
                   "stage_id": "RS-000-00", "stage_family": "RS",
                   "label_en": "Special Stages", "label_ja": "イベントステージ",
                   "list_type": "allow", "rarity_label": "Normal"}
ENUMS = {"region": ["en", "jp", "kr", "tw"], "lang": ["en", "ja", "ko", "tw"],
         "entity_type": ["unit_form", "enemy", "stage"],
         "form_label": ["normal", "evolved", "true", "ultra"],
         "list_type": ["allow", "deny"],
         "rarity_label": ["Normal", "Special", "Rare", "Super Rare", "Uber Super Rare",
                          "Legend Rare"]}
VERSION_PATTERN = r"^[0-9]+(\.[0-9]+)+$"
STAGE_ID_PATTERN = r"^[A-Z]+-[0-9]{3}-[0-9]{2,}$"
STAGE_MINIMUM_0 = {"map_index", "stage_index", "line_index", "stage_width", "enemy_base_hp",
                   "max_enemies", "time_limit_min", "enemy_base_enemy_id", "spawn_count",
                   "layer_front", "layer_back", "boss_code", "magnification_hp_pct",
                   "magnification_atk_pct", "cat_deaths_trigger", "base_hp_trigger"}

# Lower bounds for the columns added in schema 1.3.0, from the sources' readings: star levels
# count from 1, a map has at least one star level, and a zero_null column is empty instead of 0.
INCREMENT2_MINIMUM = {"rule_index": 0, "star_count": 1, "star_1_magnification_pct": 0,
                      "star_2_magnification_pct": 0, "star_3_magnification_pct": 0,
                      "star_4_magnification_pct": 0, "star_level": 1, "rarity_mask": 1,
                      "deploy_limit": 1, "cost_min": 1, "cost_max": 1, "unit_group_id": 1,
                      "star_code": 0, "hit_points": 1}


def _prop(name: str, dtype: str, unit: str | None, description: str, nullable: bool,
          example: Any = None) -> dict[str, Any]:
    jtype: Any = JSON_TYPES[dtype]
    if nullable:
        jtype = [jtype, "null"]
    if example is None:
        example = STRING_EXAMPLES.get(name, {"integer": 0, "boolean": False,
                                             "string": "text"}[dtype])
    prop: dict[str, Any] = {"description": description, "examples": [example],
                            "type": jtype, "x-unit": unit}
    if name in ENUMS:
        prop["enum"] = ENUMS[name] + ([None] if nullable else [])
    if name in ("game_version", "first_seen_version"):
        prop["pattern"] = VERSION_PATTERN
    if name in ("unit_id", "enemy_id", "form") and dtype == "integer":
        prop["minimum"] = 0
    if name == "form":
        prop["maximum"] = 3
    if name.endswith("chance_pct") or name == "threshold_pct":
        prop["minimum"] = 0
        prop["maximum"] = 100
    if name.endswith("_frames") or name in ("hp", "knockbacks", "speed", "range",
                                            "cost_eoc1_raw", "max_level", "max_plus_level",
                                            "rarity_code", "money_drop_raw", "form_count",
                                            "level") or name.startswith("growth_pct"):
        prop["minimum"] = 0
    if name.startswith("attack_") and name.endswith("_damage"):
        prop["minimum"] = 0
    if name in STAGE_MINIMUM_0 and dtype == "integer":
        prop["minimum"] = 0
    if name == "boss_code":
        prop["maximum"] = 2
    if name == "stage_id":
        prop["pattern"] = STAGE_ID_PATTERN
    if name == "stage_family":
        prop["pattern"] = r"^[A-Z]+$"
    if name in INCREMENT2_MINIMUM and dtype == "integer":
        prop["minimum"] = INCREMENT2_MINIMUM[name]
    return prop


def table_schema(registry: Registry, table: str) -> dict[str, Any]:
    nullable = nullable_columns(table)
    props: dict[str, Any] = {}
    if table in META_TABLES:
        title, description, _pk, cols = META_TABLES[table]
        for name, dtype, unit, desc, example in cols:
            props[name] = _prop(name, dtype, unit, desc, name in nullable, example)
    else:
        spec = next(t for t in CLEAN_TABLES if t.name == table)
        title, description = spec.title, spec.description
        for name in column_order(registry, table):
            c = registry.column(table, name)
            desc = f"[{c.status}; {c.label}; {_basis(c.transform)}] {c.meaning}"
            props[name] = _prop(name, c.dtype, UNIT_MAP[c.unit], desc, name in nullable)
    order = list(props)
    row_schema = {"additionalProperties": False, "properties": props, "required": order,
                  "type": "object"}
    return {
        "$id": f"https://github.com/ASM-21/bc-dataset/schemas/{table}.schema.json",
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "additionalProperties": False,
        "description": f"{description} Columns: {', '.join(order)}.",
        "properties": {
            "game_version": _prop("game_version", "string", None,
                                  "Game version of the source data.", False),
            "region": _prop("region", "string", None, "Region code.", False),
            "rows": {"description": "The table rows, sorted by primary key.", "examples": [[]],
                     "items": row_schema, "type": "array", "x-unit": None},
            "schema_version": {"description": "Version of the table schemas, SemVer.",
                               "examples": [SCHEMA_VERSION], "pattern": r"^[0-9]+\.[0-9]+\.[0-9]+$",
                               "type": "string", "x-unit": None},
            "table": {"const": table, "description": "Table name.", "examples": [table],
                      "type": "string", "x-unit": None},
        },
        "required": ["schema_version", "table", "region", "game_version", "rows"],
        "title": f"Table: {title} ({table})",
        "type": "object",
    }


def _basis(transform: str) -> str:
    return "source" if transform in ("raw", "flag") else "derived"


def all_schemas(registry: Registry) -> dict[str, str]:
    out = {}
    for name in [t.name for t in CLEAN_TABLES] + list(META_TABLES):
        schema = table_schema(registry, name)
        out[f"table_{name.lstrip('_')}{'_meta' if name.startswith('_') else ''}.schema.json"] = (
            json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    return out


def write_or_check(registry: Registry, schema_dir: Path, check: bool) -> list[str]:
    """Write the generated schemas, or list the stale ones when check is true."""
    stale = []
    for fname, text in all_schemas(registry).items():
        path = schema_dir / fname
        current = path.read_text(encoding="utf-8") if path.is_file() else None
        if current != text:
            stale.append(fname)
            if not check:
                path.write_text(text, encoding="utf-8")
    return stale
