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
    for raw_file, group in (("DataLocal/unitNNN.csv", reg.abilities),
                            ("DataLocal/t_unit.csv", reg.enemy_abilities)):
        for ab in group:
            indices = [p["raw_index"] for p in ab.params.values()] + [ab.present["raw_index"]]
            if ab.when:
                indices.append(ab.when["raw_index"])
            for i in indices:
                assert (raw_file, i) not in blocked, (ab.ability, i)


def test_ability_variants_are_exclusive(reg):
    for group in (reg.abilities, reg.enemy_abilities):
        by_key = {a.ability: a for a in group}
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
    for item in list(reg.columns) + list(reg.abilities) + list(reg.enemy_abilities):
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


def test_cross_checked_entries_carry_the_asterisk(reg):
    """D-41: cross-checked with unproven independence is shown as cross-checked*."""
    for item in list(reg.columns) + list(reg.abilities) + list(reg.enemy_abilities):
        assert item.independence_unproven is (item.verification == "cross-checked"), item
        if item.independence_unproven:
            assert item.label == "cross-checked*"
        else:
            assert item.label == item.verification


def _registry_copy(tmp_path, change):
    from bc_dataset import registry
    data = yaml.safe_load((ROOT / "registry" / "columns.yml").read_text(encoding="utf-8"))
    change(data)
    path = tmp_path / "columns.yml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return registry.load, path


def test_a_wrong_asterisk_is_refused(tmp_path):
    import pytest

    from bc_dataset.registry import RegistryError

    def add(data):
        entry = next(c for c in data["columns"] if not c["independence_unproven"])
        entry["independence_unproven"] = True
    load, path = _registry_copy(tmp_path, add)
    with pytest.raises(RegistryError, match="independence_unproven"):
        load(path)


def test_confirmed_independence_lifts_the_asterisk(tmp_path):
    """Listing a source under independence_confirmed is the one place that lifts it."""
    def confirm(data):
        data["verification_rule"]["independence_confirmed"] = ["wiki_sample"]
        for item in data["columns"] + data["abilities"] + data["enemy_abilities"]:
            item["independence_unproven"] = False
    load, path = _registry_copy(tmp_path, confirm)
    reg2 = load(path)
    assert not any(c.independence_unproven for c in reg2.columns)
    assert {c.label for c in reg2.columns} <= {"cross-checked", "single-source"}


def test_columns_table_and_schemas_show_the_labels(reg):
    """D-53, D-54: only columns with a recorded wiki sample are cross-checked*."""
    import json

    from bc_dataset import build, output
    from tests.conftest import FIXTURE_INPUT
    rows = output.columns_rows(reg, build.header_cells(FIXTURE_INPUT / "0.1.1jp", reg))
    starred = {(r["table"], r["name"]) for r in rows if r["independence_unproven"]}
    sampled = {(c.table, c.name) for c in reg.columns
               if "wiki_sample" in {s["source"] for s in c.sources}}
    assert starred == sampled and starred
    for r in rows:
        want = "cross-checked*" if (r["table"], r["name"]) in starred else r["verification"]
        assert r["verification_shown"] == want
    assert {r["verification"] for r in rows} == {"single-source", "cross-checked"}
    schema = json.loads((ROOT / "schemas" / "table_unit_form_stats.schema.json").read_text())
    hp = schema["properties"]["rows"]["items"]["properties"]["hp"]["description"]
    assert hp.startswith("[single-source; cross-checked*;")


def test_battlecatsinfo_is_a_consistency_check_only(tmp_path, reg):
    """D-53: battlecatsinfo's formulas mostly follow BCU (its issue 50), so it raises no label."""
    import pytest

    from bc_dataset.registry import RegistryError
    rule = reg.raw["verification_rule"]
    assert "battlecatsinfo_xcheck" not in rule["independent_sources"]
    assert "battlecatsinfo_xcheck" in rule["consistency_checks"]

    def promote(data):
        entry = next(c for c in data["columns"] if {s["source"] for s in c["sources"]}
                     >= {"bcu", "battlecatsinfo_xcheck"}
                     and "wiki_sample" not in {s["source"] for s in c["sources"]})
        entry["verification"] = "cross-checked"
        entry["independence_unproven"] = True
    load, path = _registry_copy(tmp_path, promote)
    with pytest.raises(RegistryError, match="allow only single-source"):
        load(path)


def test_check_files_and_provenance_call_battlecatsinfo_a_consistency_check(fixture_build):
    """Audit 4, A4-m2: D-53 made battlecatsinfo a consistency check; the release metadata and
    the check files' caveat (written for the GitHub copy's 14.7.0) had not followed."""
    import json

    from bc_dataset import crosscheck
    for name in ("battlecatsinfo_crosscheck.yml", "battlecatsinfo_stage_crosscheck.yml"):
        doc = yaml.safe_load((ROOT / "registry" / "checks" / name).read_text(encoding="utf-8"))
        assert doc["caveat"] == crosscheck.CAVEAT
        assert "GitHub copy" not in doc["caveat"]
    provenance = sorted(fixture_build.glob("*/PROVENANCE.json"))
    assert provenance
    for path in provenance:
        credits = json.loads(path.read_text(encoding="utf-8"))["credits"]
        assert "cross-check" not in credits and "Consistency check" in credits
