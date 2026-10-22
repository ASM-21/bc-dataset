"""Claim producers for bc-dataset docs.

Every number in README.md and docs/ comes from a committed output: samples/,
data/state/, LATEST.json, registry/columns.yml or registry/checks/.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REGIONS = ("en", "jp", "kr", "tw")
CLEAN = ("units", "unit_forms", "unit_form_stats", "unit_form_abilities", "enemies",
         "enemy_stats", "names")


def _summary(region: str) -> dict:
    return json.loads((ROOT / "data" / "state" / region / "summary.json").read_text("utf-8"))


def _latest() -> dict:
    return json.loads((ROOT / "LATEST.json").read_text("utf-8"))


def _registry() -> dict:
    return yaml.safe_load((ROOT / "registry" / "columns.yml").read_text("utf-8"))


def _xcheck() -> dict:
    path = ROOT / "registry" / "checks" / "battlecatsinfo_crosscheck.yml"
    return yaml.safe_load(path.read_text("utf-8"))


def _xresult(region: str) -> dict:
    return next(r for r in _xcheck()["results"] if r["region"] == region)


def _num(n: int) -> str:
    return f"{n:,}"


def rows(region: str, table: str) -> Callable[[], str]:
    return lambda: _num(_summary(region)["rows"][table])


def version(region: str) -> Callable[[], str]:
    return lambda: _latest()["regions"][region]["game_version"]


def sha(region: str) -> Callable[[], str]:
    return lambda: _latest()["regions"][region]["asset_sha256"]


def agree(region: str, table: str, column: str) -> Callable[[], str]:
    def produce() -> str:
        r = _xresult(region)[table][column]
        return f"{_num(r['equal'])} of {_num(r['compared'])}"
    return produce


def agree_range(region: str, table: str) -> Callable[[], str]:
    def produce() -> str:
        pcts = [v["agreement_pct"] for v in _xresult(region)[table].values()]
        lo, hi = min(pcts), max(pcts)
        return f"{lo}%" if lo == hi else f"{lo}% to {hi}%"
    return produce


def column_count() -> str:
    return str(len(_registry()["columns"]))


def ability_count() -> str:
    return str(len(_registry()["abilities"]))


def verification_count(label: str) -> Callable[[], str]:
    def produce() -> str:
        reg = _registry()
        items = [c["verification"] for c in reg["columns"]] + [
            a["verification"] for a in reg["abilities"]]
        return str(Counter(items)[label])
    return produce


def status_count(label: str) -> Callable[[], str]:
    def produce() -> str:
        reg = _registry()
        items = [c["status"] for c in reg["columns"]] + [a["status"] for a in reg["abilities"]]
        return str(Counter(items)[label])
    return produce


def regional_difference_count() -> str:
    data = yaml.safe_load((ROOT / "registry" / "regional_differences.yml").read_text("utf-8"))
    return str(len(data["differences"]))


CLAIMS: dict[str, Callable[[], str]] = {
    "formcount-agree-en": agree("en", "units", "form_count"),
    "column-count": column_count,
    "ability-count": ability_count,
    "regional-difference-count": regional_difference_count,
}
for _label in ("verified-in-game", "cross-checked", "single-source", "unverified"):
    CLAIMS[f"verification-{_label}"] = verification_count(_label)
for _label in ("confirmed", "single-source"):
    CLAIMS[f"status-{_label}"] = status_count(_label)
for _region in REGIONS:
    CLAIMS[f"version-{_region}"] = version(_region)
    CLAIMS[f"sha-{_region}"] = sha(_region)
    for _table in CLEAN:
        CLAIMS[f"rows-{_region}-{_table}"] = rows(_region, _table)
for _region in REGIONS:
    for _table in ("unit_form_stats", "units", "enemy_stats", "names"):
        result = None
        try:
            result = _xresult(_region)[_table]
        except (StopIteration, FileNotFoundError, KeyError):
            continue
        for _col in result:
            CLAIMS[f"xcheck-{_region}-{_table}-{_col}"] = agree(_region, _table, _col)
        if result:
            CLAIMS[f"xcheck-range-{_region}-{_table}"] = agree_range(_region, _table)
