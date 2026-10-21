"""Demo claim producer for bc-template. Delete in M1 with template_demo/."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMO_OUTPUT = ROOT / "template_demo" / "output" / "SYNTHETIC_demo_output.json"


def record_count() -> str:
    data = json.loads(DEMO_OUTPUT.read_text(encoding="utf-8"))
    return str(len(data["SYNTHETIC_records"]))


CLAIMS = {"template-demo-record-count": record_count}
