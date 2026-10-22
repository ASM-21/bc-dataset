"""The Python snippets shown in README.md are the files that `make examples` runs."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_readme_snippets_match_example_files():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```python\n(.*?)```", readme, re.S)
    for name in ("quickstart_pandas.py", "quickstart_duckdb.py"):
        text = (ROOT / "examples" / name).read_text(encoding="utf-8")
        assert text in blocks, f"README does not show examples/{name} verbatim"
        assert len(text.splitlines()) == 3
