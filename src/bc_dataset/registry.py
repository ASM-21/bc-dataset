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


@dataclass(frozen=True)
class Registry:
    path: Path
    raw: dict[str, Any]
    columns: tuple[Column, ...]
    abilities: tuple[Ability, ...]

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


def load(path: Path = DEFAULT_PATH) -> Registry:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    columns = tuple(
        Column(
            table=e["table"], name=e["name"], raw_file=e.get("raw_file"),
            raw_index=e.get("raw_index"), transform=e["transform"], dtype=e["dtype"],
            unit=e["unit"], meaning=e["meaning"], higher_is_better=e["higher_is_better"],
            status=e["status"], verification=e["verification"],
            sources=tuple(e["sources"]), notes=e.get("notes", ""),
        )
        for e in data["columns"]
    )
    abilities = tuple(
        Ability(
            ability=a["ability"], kind=a["kind"], meaning=a["meaning"], present=a["present"],
            when=a.get("when"), params=a["params"], status=a["status"],
            verification=a["verification"], sources=tuple(a["sources"]),
        )
        for a in data["abilities"]
    )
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
    names = [a.ability for a in abilities]
    if len(names) != len(set(names)):
        raise RegistryError("duplicate ability key in registry")
    return Registry(path=path, raw=data, columns=columns, abilities=abilities)
