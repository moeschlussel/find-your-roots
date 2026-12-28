"""Regenerate the standalone, offline Start Here page after editing the catalog or skills."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent


def render():
    data = json.loads((ROOT / "strategies.json").read_text(encoding="utf-8"))
    for key, item in data["skills"].items():
        raw = (ROOT / "skills" / key / "SKILL.md").read_text(encoding="utf-8")
        item["guide"] = raw.split("\n\n", 3)[3].strip()
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = (ROOT / "picker.template.html").read_text(encoding="utf-8")
    return template.replace("/*CATALOG*/null", payload)


if __name__ == "__main__":
    (ROOT / "Start Here.html").write_text(render(), encoding="utf-8")
