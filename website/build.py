"""Build a single offline HTML file from an approved archive JSON document."""
from urllib.parse import urlsplit, parse_qsl
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}\Z")
IMAGE = re.compile(r"data:image/(?:jpeg|png|webp);base64,[A-Za-z0-9+/]+={0,2}\Z")


def validate_link(value):
    if not isinstance(value, str) or re.search(r"[\\\s\x00-\x1f]", value):
        raise ValueError("Use a stable HTTP or HTTPS source link")
    parts = urlsplit(value)
    if (parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None
            or any(re.search(r"token|signature|session|password|^sig$|^auth$|api[_-]?key", key, re.I)
                   for key, _ in parse_qsl(parts.query, keep_blank_values=True))):
        raise ValueError("Use a source link without credentials or temporary access parameters")


def validate(case):
    for key in ("title", "edition"):
        if not isinstance(case.get(key), str) or not case[key].strip():
            raise ValueError(f"Missing {key}")
    if type(case.get("fictional")) is not bool:
        raise ValueError("Specify fictional as true or false")
    ids = {}
    for key in ("people", "places", "sources", "questions", "stories", "routes"):
        entries = [row["id"] for row in case[key]]
        if any(not isinstance(value, str) or not ID.fullmatch(value) for value in entries):
            raise ValueError(f"Invalid ID in {key}")
        if len(set(entries)) != len(entries):
            raise ValueError(f"Duplicate ID in {key}")
        ids[key] = set(entries)

    def reference(key, value):
        if value not in ids[key]:
            raise ValueError(f"Unknown {key} reference: {value}")

    reference("people", case["root"])
    for person in case["people"]:
        if person.get("place"):
            reference("places", person["place"])
        if not case["fictional"] and (person.get("approved") is not True or person.get("deceased") is not True):
            raise ValueError("Private exports require each person to be explicitly approved and deceased")
        for key in ("birth", "death"):
            if person.get(key) is not None and (type(person[key]) is not int or not 1 <= person[key] <= 9999):
                raise ValueError(f"Invalid {key} year")
        if person.get("birth") and person.get("death") and person["birth"] > person["death"]:
            raise ValueError("A death year precedes its birth year")
    for key in ("sources", "events", "routes", "questions", "stories"):
        for row in case[key]:
            for value in row.get("people", []):
                reference("people", value)
            for value in row.get("sources", []):
                reference("sources", value)
            if row.get("source"):
                reference("sources", row["source"])
            if row.get("place"):
                reference("places", row["place"])
    for place in case["places"]:
        latitude,longitude=place.get("latitude"),place.get("longitude")
        if latitude is not None or longitude is not None:
            if (type(latitude) not in (int,float) or type(longitude) not in (int,float)
                    or not -90 <= latitude <= 90 or not -180 <= longitude <= 180):
                raise ValueError("Invalid geographic coordinates")
        for axis in ("x", "y"):
            if type(place[axis]) not in (int, float) or not 0 <= place[axis] <= 100:
                raise ValueError("Atlas positions must be numbers from 0 to 100")
    for pair in case.get("partnerships", []):
        if len(pair["people"]) != 2 or pair["people"][0]==pair["people"][1] or pair["certainty"] not in ("documented","proposed"):
            raise ValueError("A partnership requires two distinct people and certainty")
        for person in pair["people"]:
            reference("people",person)
        reference("sources",pair["source"])
    for stop in case.get("tour", []):
        if stop.get("media") and not ID.fullmatch(stop["media"]):
            raise ValueError("Invalid tour media ID")
        for person in stop.get("people", []):
            reference("people", person)
        for source in stop.get("sources", []):
            reference("sources", source)
    for source in case["sources"]:
        for field in ("url", "collectionUrl"):
            if source.get(field) not in (None, ""):
                validate_link(source[field])
        if source.get("asset") and (not ID.fullmatch(source["asset"])
                                    or source.get("assetType") not in ("image", "document")):
            raise ValueError("Protected media needs a valid ID and image or document asset type")
        for mark in source.get("marks", []):
            axes=[mark.get(key) for key in ("x","y")]
            if any(value is not None for value in axes) and any(
                    type(value) not in (int,float) or not 0 <= value <= 100 for value in axes):
                raise ValueError("Source annotation coordinates must be numbers from 0 to 100")
            for person in mark.get("people", []):
                reference("people", person)
        if source.get("image") and not IMAGE.fullmatch(source["image"]):
            raise ValueError("Images must be approved embedded JPEG, PNG or WebP data")
    for route in case["routes"]:
        reference("places", route["fromId"])
        reference("places", route["toId"])
    pairs = set()
    parents = {}
    for link in case["relations"]:
        for key in ("parent", "child"):
            reference("people", link[key])
        reference("sources", link["source"])
        if link.get("role", "parent") not in ("parent", "biological", "adoptive", "step", "guardian"):
            raise ValueError("Unknown family relationship role")
        pair = (link["parent"], link["child"])
        if pair[0] == pair[1] or pair in pairs:
            raise ValueError("Self-referential or repeated relationship")
        pairs.add(pair)
        parents.setdefault(pair[1], []).append(pair[0])
    for row in case["relations"] + case["routes"]:
        if row["certainty"] not in ("documented", "proposed"):
            raise ValueError("Invalid certainty")

    def check_cycles(person, path):
        if person in path:
            raise ValueError("Ancestry contains a cycle")
        for parent in parents.get(person, []):
            check_cycles(parent, path | {person})

    for person in parents:
        check_cycles(person, set())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.case.resolve() == args.output.resolve():
        parser.error("Choose an output file separate from the case file")
    try:
        case = json.loads(args.case.read_text(encoding="utf-8"))
        validate(case)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    args.output.write_text(render(case), encoding="utf-8")


def render(case):
    """Render a validated case as an offline HTML document."""
    source = ROOT / "src"
    world_land = (source / "world-land.path").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"[MZ0-9., -]+",world_land):
        raise ValueError("Invalid bundled world land outline")
    if not any("latitude" in place and "longitude" in place for place in case["places"]):
        world_land = ""
    replacements = {
        "/* STYLES */": (source / "style.css").read_text(encoding="utf-8"),
        "/* APPLICATION */": (source / "app.js").read_text(encoding="utf-8").replace("WORLD_MAP_PATH",world_land),
        "CASE_DATA": json.dumps(case, ensure_ascii=True, allow_nan=False).replace("<", "\\u003c"),
    }
    template = (source / "index.html").read_text(encoding="utf-8")
    page = re.sub("|".join(map(re.escape, replacements)), lambda match: replacements[match[0]], template)
    return page


if __name__ == "__main__":
    main()
