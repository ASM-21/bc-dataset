"""Load the column registry (registry/columns.yml) and answer questions about it.

The registry is the single place that says which raw index feeds which clean
column, with its sources and status. The builder reads columns through it, so
a wrong registry entry produces wrong output that the tests can catch.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .rawio import HEADER_ROW_FILES

REGISTRY_REL = Path("registry") / "columns.yml"


def find_root(package_root: Path | None = None, cwd: Path | None = None) -> Path:
    """The repo folder that holds registry/, schemas/ and docs/.

    Run from a source checkout, that is two levels above this file. After
    `pip install`, the package sits in site-packages without those folders, so
    the current folder is used when it is a clone of the repo. If neither has
    the registry, the package location is returned and the CLI reports that
    it must be run from a clone.
    """
    package_root = package_root or Path(__file__).resolve().parents[2]
    cwd = cwd or Path.cwd()
    if (package_root / REGISTRY_REL).is_file():
        return package_root
    if (cwd / REGISTRY_REL).is_file():
        return cwd.resolve()
    return package_root


ROOT = find_root()
DEFAULT_PATH = ROOT / REGISTRY_REL
PUBLISHABLE = {"confirmed", "single-source"}


class RegistryError(Exception):
    pass


LABEL_RANK = {"unverified": 0, "single-source": 1, "cross-checked": 2, "verified-in-game": 3}


def independent_sources(raw: dict[str, Any]) -> tuple[set[str], int]:
    """The recorded list of source ids that count toward cross-checked, and how many are needed.

    The list lives in registry/columns.yml under verification_rule, so the rule can be
    changed in one place (docs/DECISIONS.md D-29).
    """
    rule = raw.get("verification_rule") or {}
    return set(rule.get("independent_sources", [])), int(rule.get("min_independent_sources", 2))


def highest_label(raw: dict[str, Any], sources: list[dict[str, str]] | tuple) -> str:
    """The highest verification label the sources allow under the recorded rule.

    verified-in-game needs a golden case and is never computed here.
    """
    counted, needed = independent_sources(raw)
    found = {s["source"] for s in sources} & counted
    return "cross-checked" if len(found) >= needed else "single-source"


def independence_unproven(raw: dict[str, Any], verification: str, status: str,
                          sources: list[dict[str, str]] | tuple) -> bool:
    """Whether a cross-checked entry still waits for its sources' independence (D-41).

    True for a cross-checked entry unless a wiki check has made it confirmed, or one of
    its counted sources is listed under verification_rule.independence_confirmed.
    """
    if verification != "cross-checked" or status == "confirmed":
        return False
    rule = raw.get("verification_rule") or {}
    counted, _needed = independent_sources(raw)
    shown = set(rule.get("independence_confirmed", []))
    found = {s["source"] for s in sources} & counted
    return not (found & shown)


def shown_label(verification: str, unproven: bool) -> str:
    """The label as people read it: cross-checked* while independence is unproven."""
    return f"{verification}*" if unproven else verification


@dataclass(frozen=True)
class Column:
    table: str
    name: str
    raw_file: str | None
    raw_index: int | None
    transform: str
    dtype: str
    unit: str
    meaning: str
    higher_is_better: str
    status: str
    verification: str
    sources: tuple[dict[str, str], ...]
    notes: str
    independence_unproven: bool = False
    # For raw files whose first line names the cells (rawio.HEADER_ROW_FILES, D-69): the cell's
    # name in that line. raw_index is then the cell in the registry's reference layout, and
    # raw_index_by_layout (Map_option.csv only) gives the cell for each known layout, keyed by
    # the number of cells.
    raw_header: str | None = None
    raw_index_by_layout: dict[str, int] | None = None

    @property
    def label(self) -> str:
        return shown_label(self.verification, self.independence_unproven)


@dataclass(frozen=True)
class Ability:
    ability: str
    kind: str
    meaning: str
    present: dict[str, Any]
    when: dict[str, Any] | None
    params: dict[str, dict[str, Any]]
    status: str
    verification: str
    sources: tuple[dict[str, str], ...]
    independence_unproven: bool = False

    @property
    def label(self) -> str:
        return shown_label(self.verification, self.independence_unproven)


@dataclass(frozen=True)
class Registry:
    path: Path
    raw: dict[str, Any]
    columns: tuple[Column, ...]
    abilities: tuple[Ability, ...]
    enemy_abilities: tuple[Ability, ...] = ()

    def table_columns(self, table: str) -> list[Column]:
        return [c for c in self.columns if c.table == table]

    def column(self, table: str, name: str) -> Column:
        for c in self.columns:
            if c.table == table and c.name == name:
                return c
        raise RegistryError(f"no registry entry for {table}.{name}")

    def raw_columns(self, table: str, raw_file: str) -> list[Column]:
        return [c for c in self.columns
                if c.table == table and c.raw_file == raw_file and c.raw_index is not None]


STAGE_FAMILIES_FILE = "stage_families.yml"


def stage_families(registry: Registry) -> dict[str, dict[str, Any]]:
    """stage_family -> entry of registry/stage_families.yml (labels and map number link, D-44)."""
    path = registry.path.parent / STAGE_FAMILIES_FILE
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    out: dict[str, dict[str, Any]] = {}
    for entry in data["families"]:
        if entry["stage_family"] in out:
            raise RegistryError(f"{path.name}: family {entry['stage_family']} is listed twice")
        out[entry["stage_family"]] = entry
    links = [e["map_option_collection"] for e in out.values()
             if e["map_option_collection"] is not None]
    if len(links) != len(set(links)):
        raise RegistryError(f"{path.name}: two families share one map_option_collection")
    return out


def _check_raw_header(c: Column) -> None:
    """A column read from a header-row file names its cell; no other column does (D-69)."""
    label = f"{c.table}.{c.name}"
    in_header_file = c.raw_file in HEADER_ROW_FILES and c.raw_index is not None
    if in_header_file and not c.raw_header:
        raise RegistryError(f"{label} is read from {c.raw_file}, whose first line names its "
                            "cells; give its raw_header (D-69)")
    if c.raw_header and not in_header_file:
        raise RegistryError(f"{label} has a raw_header but is not read from a header-row file")
    if c.raw_index_by_layout is not None:
        if c.raw_file != "DataLocal/Map_option.csv":
            raise RegistryError(f"{label}: raw_index_by_layout is only for Map_option.csv, the "
                                "one file read by its header row")
        if c.raw_index_by_layout.get("17") != c.raw_index:
            raise RegistryError(f"{label}: raw_index must be the 17-cell layout's cell "
                                f"({c.raw_index_by_layout.get('17')})")


def load(path: Path = DEFAULT_PATH) -> Registry:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    columns = tuple(
        Column(
            table=e["table"], name=e["name"], raw_file=e.get("raw_file"),
            raw_index=e.get("raw_index"), transform=e["transform"], dtype=e["dtype"],
            unit=e["unit"], meaning=e["meaning"], higher_is_better=e["higher_is_better"],
            status=e["status"], verification=e["verification"],
            sources=tuple(e["sources"]), notes=e.get("notes", ""),
            independence_unproven=e["independence_unproven"],
            raw_header=e.get("raw_header"), raw_index_by_layout=e.get("raw_index_by_layout"),
        )
        for e in data["columns"]
    )
    def _abilities(key: str) -> tuple[Ability, ...]:
        return tuple(
            Ability(
                ability=a["ability"], kind=a["kind"], meaning=a["meaning"],
                present=a["present"], when=a.get("when"), params=a["params"],
                status=a["status"], verification=a["verification"],
                sources=tuple(a["sources"]), independence_unproven=a["independence_unproven"],
            )
            for a in data.get(key) or []
        )

    abilities = _abilities("abilities")
    enemy_abilities = _abilities("enemy_abilities")
    seen: set[tuple[str, str]] = set()
    for c in columns:
        key = (c.table, c.name)
        if key in seen:
            raise RegistryError(f"duplicate registry entry {c.table}.{c.name}")
        seen.add(key)
        if c.status not in PUBLISHABLE:
            raise RegistryError(
                f"{c.table}.{c.name} has status {c.status!r}; only confirmed and single-source "
                "columns may be listed as table columns (unknown ones go under not_published)")
        if not c.sources:
            raise RegistryError(f"{c.table}.{c.name} has no sources")
        _check_raw_header(c)
    for item in list(columns) + list(abilities) + list(enemy_abilities):
        allowed = highest_label(data, item.sources)
        if LABEL_RANK[item.verification] > LABEL_RANK[allowed]:
            label = getattr(item, "name", None) or getattr(item, "ability", "")
            raise RegistryError(
                f"{label} is labelled {item.verification}, but its sources allow only {allowed} "
                "under verification_rule in registry/columns.yml")
        want = independence_unproven(data, item.verification, item.status, item.sources)
        if item.independence_unproven is not want:
            label = getattr(item, "name", None) or getattr(item, "ability", "")
            raise RegistryError(
                f"{label} has independence_unproven {item.independence_unproven}, but the "
                f"recorded rule gives {want} (verification_rule in registry/columns.yml, D-41)")
    for group in (abilities, enemy_abilities):
        names = [a.ability for a in group]
        if len(names) != len(set(names)):
            raise RegistryError("duplicate ability key in registry")
    return Registry(path=path, raw=data, columns=columns, abilities=abilities,
                    enemy_abilities=enemy_abilities)
