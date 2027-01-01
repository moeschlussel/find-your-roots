"""Read selected evidence from one private Field Kit round, without network access."""
import argparse
import json
from pathlib import Path


def select(row, ids):
    if not ids:
        raise ValueError("Choose at least one search ID")
    searches = row["searches"]
    by_id = {s["id"]: s for s in searches}
    if len(by_id) != len(searches):
        raise ValueError("Duplicate search IDs in this round")
    wanted = set(ids)
    if wanted - by_id.keys():
        raise ValueError("Unknown ID in this round")
    claims = [c for c in row["claims"] if wanted.intersection(c["sources"])]
    # Include co-cited evidence even when its reading challenges the identification.
    linked = wanted.union(*(c["sources"] for c in claims))
    return {
        "round": row.get("round"),
        "searches": [s for s in searches if s["id"] in linked],
        "claims": claims,
        "missing_sources": sorted(linked - by_id.keys()),
        "scope": "Selected claims in one round only. Check holds, other rounds and contrary claims separately.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("round_file", type=Path)
    parser.add_argument("ids", nargs="+")
    args = parser.parse_args()
    try:
        row = json.loads(args.round_file.read_text(encoding="utf-8"))
        print(json.dumps(select(row, args.ids), ensure_ascii=False, separators=(",", ":")))
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
