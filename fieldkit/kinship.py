"""Trace a cited parent-child path between two people in a curated Field Kit edition."""
import argparse
from collections import deque
from pathlib import Path
import unicodedata

from website import load_edition, require

GRADES = ("supported", "probable", "possible")


def climbs(parents, start, allowed):
    """Store shortest routes to ancestors without enumerating every pedigree path."""
    found = {start: (0, None)}
    queue = deque([start])
    while queue:
        child = queue.popleft()
        for link in parents[child]:
            ancestor = link["parent"]
            if ancestor not in found and link["status"] in allowed:
                found[ancestor] = (found[child][0] + 1, link)
                queue.append(ancestor)
    return found


def leg(found, ancestor):
    edges = []
    while (edge := found[ancestor][1]) is not None:
        edges.append(edge)
        ancestor = edge["child"]
    return edges


def trace(data, start, target, supported_only=False):
    """Choose one strongest, then shortest route through a shared ancestor or endpoint."""
    parents = {p["id"]: [] for p in data["people"]}
    require(start in parents and target in parents, "Unknown person ID")
    require(start != target, "Choose two distinct people")
    for link in sorted(data["links"], key=lambda e: e["parent"]):
        parents[link["child"]].append(link)
    for level in range(1, 2 if supported_only else 4):
        left = climbs(parents, start, GRADES[:level])
        right = climbs(parents, target, GRADES[:level])
        common = left.keys() & right.keys()
        if common:
            top = min(common, key=lambda k: (left[k][0] + right[k][0], k))
            return (GRADES[level-1], top, leg(left, top)[::-1], leg(right, top))
    return None


def describe(data, start, target, supported_only=False):
    result = trace(data, start, target, supported_only)
    if result is None:
        return "No qualifying ancestry path in this edition. Other connections remain open."
    grade, top, up, down = result
    people = {p["id"]: p["name"] for p in data["people"]}
    sources = {s["id"]: s for s in data["sources"]}
    def label(pid):
        return f"{people[pid]} ({pid})"
    lines = [f"One path via {label(top)} · weakest link {grade}", label(start)]
    for direction, edges in (("parent", up), ("child", down)):
        for e in edges:
            s = sources[e["source"]]
            lines.append(f"  → {direction} {label(e[direction])} · {e['status']} · "
                         f"{s['id']} · {s['title']} · {s['locator']}")
    lines.append("These are the edition’s labels. Check the evidence for every step.")
    return "\n".join("".join(" " if unicodedata.category(c) in {"Cc", "Cf"} else c
                             for c in line) for line in lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", type=Path)
    parser.add_argument("start")
    parser.add_argument("target")
    parser.add_argument("--supported-only", action="store_true")
    args = parser.parse_args()
    try:
        print(describe(load_edition(args.edition), args.start, args.target, args.supported_only))
    except (OSError, ValueError) as err:
        parser.error(str(err))
