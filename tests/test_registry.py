"""The column registry: coverage, sources and consistency."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import yaml

from bc_dataset import schemagen
from bc_dataset.tables import CLEAN_TABLES, column_order

ROOT = Path(__file__).resolve().parent.parent


def test_every_clean_column_has_a_sourced_entry(reg):
    for table in CLEAN_TABLES:
        names = column_order(reg, table.name)
        assert names, table.name
        for name in names:
            col = reg.column(table.name, name)
            assert col.sources, f"{table.name}.{name} has no source"
            assert col.status in {"confirmed", "single-source"}
            for s in col.sources:
                assert s["source"] in reg.raw["sources"], s
                assert s["path"] and s["showed"]


def test_primary_keys_are_columns(reg):
    for table in CLEAN_TABLES:
        assert set(table.primary_key) <= set(column_order(reg, table.name))


def test_no_raw_index_is_read_twice_in_one_table(reg):
    seen = Counter((c.table, c.raw_file, c.raw_index) for c in reg.columns
                   if c.raw_index is not None)
    assert [k for k, n in seen.items() if n > 1] == []


def test_published_indices_are_not_listed_as_not_published(reg):
    blocked = {(n["raw_file"], i) for n in reg.raw["not_published"] for i in n["raw_indices"]}
    for c in reg.columns:
        if c.raw_index is not None and c.table != "names":
            assert (c.raw_file, c.raw_index) not in blocked, (c.table, c.name)
    unit_file = "DataLocal/unitNNN.csv"
    for ab in reg.abilities:
        indices = [p["raw_index"] for p in ab.params.values()] + [ab.present["raw_index"]]
        for i in indices:
            assert (unit_file, i) not in blocked, (ab.ability, i)


def test_ability_variants_are_exclusive(reg):
    by_key = {a.ability: a for a in reg.abilities}
    for a, b in (("wave", "mini_wave"), ("surge", "mini_surge")):
        assert by_key[a].when["raw_index"] == by_key[b].when["raw_index"]
        assert {by_key[a].when["rule"], by_key[b].when["rule"]} == {"eq1", "ne1"}


def test_column_names_carry_units(reg):
    for c in reg.columns:
        if c.unit == "frames":
            assert c.name.endswith("_frames"), c.name
        if c.unit == "percent":
            assert "_pct" in c.name, c.name


def test_generated_schemas_are_current(reg):
    assert schemagen.write_or_check(reg, ROOT / "schemas", check=True) == []


def test_regional_differences_file_loads():
    data = yaml.safe_load((ROOT / "registry" / "regional_differences.yml").read_text())
    assert isinstance(data["differences"], list)


def test_verification_labels_follow_the_recorded_rule(reg):
    """D-29: only sources in verification_rule count; nyanko is not among them."""
    from bc_dataset.registry import highest_label, independent_sources
    counted, needed = independent_sources(reg.raw)
    assert "nyanko" not in counted
    assert needed == 2
    for item in list(reg.columns) + list(reg.abilities):
        assert item.verification == highest_label(reg.raw, item.sources) or (
            item.verification == "single-source"), item


def test_a_label_above_the_rule_is_refused(tmp_path):
    import pytest

    from bc_dataset import registry
    data = yaml.safe_load((ROOT / "registry" / "columns.yml").read_text(encoding="utf-8"))
    entry = next(c for c in data["columns"] if c["verification"] == "single-source"
                 and {s["source"] for s in c["sources"]} == {"bcu", "nyanko"})
    entry["verification"] = "cross-checked"
    path = tmp_path / "columns.yml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    with pytest.raises(registry.RegistryError, match="allow only single-source"):
        registry.load(path)
