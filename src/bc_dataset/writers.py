"""Write tables as CSV, Parquet and JSON, byte for byte the same for the same input.

- CSV: UTF-8, "\\n" line ends, a header row, booleans as true/false, empty
  cell for null, minimal quoting.
- Parquet: an explicit Arrow schema (int64, bool, string), no pandas metadata,
  default compression of the pinned pyarrow version.
- JSON: {"schema_version", "table", "region", "game_version", "rows"} through
  tools/stable_json.py rules (sorted keys, fixed separators).
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

ARROW_TYPES = {"integer": pa.int64(), "boolean": pa.bool_(), "string": pa.string()}


def csv_text(columns: list[str], rows: list[dict[str, Any]]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(columns)
    for row in rows:
        writer.writerow([_csv_cell(row[c]) for c in columns])
    return buf.getvalue()


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def read_csv(path: Path, types: dict[str, str], nullable: set[str] | None = None
             ) -> list[dict[str, Any]]:
    """Read a CSV written by csv_text back into typed row dicts.

    An empty cell is null for non-string columns and for nullable string columns.
    """
    nullable = nullable or set()
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        out = []
        for raw in reader:
            row: dict[str, Any] = {}
            for key, text in raw.items():
                kind = types[key]
                if text == "" and (kind != "string" or key in nullable):
                    row[key] = None
                elif kind == "integer":
                    row[key] = int(text)
                elif kind == "boolean":
                    if text not in ("true", "false"):
                        raise ValueError(f"{path.name}: {key}: {text!r} is not true or false")
                    row[key] = text == "true"
                else:
                    row[key] = text
            out.append(row)
        return out


def arrow_table(columns: list[str], types: dict[str, str], rows: list[dict[str, Any]]) -> pa.Table:
    schema = pa.schema([pa.field(c, ARROW_TYPES[types[c]]) for c in columns])
    arrays = [pa.array([r[c] for r in rows], type=ARROW_TYPES[types[c]]) for c in columns]
    return pa.Table.from_arrays(arrays, schema=schema)


def write_parquet(path: Path, table: pa.Table) -> None:
    pq.write_table(table, path, compression="zstd", use_dictionary=False,
                   write_statistics=False, store_schema=False)


def read_parquet(path: Path) -> list[dict[str, Any]]:
    return pq.read_table(path).to_pylist()


def json_text(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2,
                      separators=(", ", ": ")) + "\n"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_text_if_changed(path: Path, text: str) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return False
    path.write_text(text, encoding="utf-8", newline="\n")
    return True
