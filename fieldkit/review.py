"""Review saved Field Kit proposals locally. Never writes to the research rounds or tree."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import unicodedata
import kit

ACTIONS = ("keep", "hold", "reject", "withdraw", "reopen")


def proposals(case):
    """Resolve citations within each round. Group only identical proposals and evidence."""
    items = {}
    for path in sorted((case / "rounds").glob("[0-9]*.json")):
        kit.required(path.is_file() and not path.is_symlink(), "Unsafe round file")
        row = kit.read(path)
        kit.required(isinstance(row, dict), "Invalid round")
        kit.validate({k: v for k, v in row.items() if k not in {"round", "time", "task"}})
        sources = {s["id"]: s for s in row["searches"]}
        for n, claim in enumerate(row["claims"], 1):
            payload = {k: v for k, v in claim.items() if k != "sources"}
            evidence = [{k: v for k, v in sources[s].items() if k != "id"}
                        for s in claim["sources"]]
            payload["evidence"] = sorted(evidence, key=lambda s: json.dumps(s, sort_keys=True))
            raw = json.dumps(payload, sort_keys=True).encode()
            uid = hashlib.sha256(raw).hexdigest()
            item = items.setdefault(uid, dict(payload, occurrences=[], decisions=[]))
            item["occurrences"].append(f"{path.name} #{n} ({', '.join(claim['sources'])})")
    return items


def load(case):
    kit.check_case(case)
    folder = case / "review"
    ledger = folder / "decisions.json"
    kit.required(folder.is_dir() and not folder.is_symlink() and not ledger.is_symlink(),
                 "Expected a private review directory and local ledger")
    entries = kit.read(ledger) if ledger.exists() else []
    kit.required(isinstance(entries, list), "Invalid decision ledger")
    items = proposals(case)
    for e in entries:
        kit.required(isinstance(e, dict) and set(e) == {"id", "time", "action", "reason", "revisit"}
                     and all(isinstance(v, str) and v.strip() for v in e.values())
                     and e["action"] in ACTIONS, "Invalid decision entry")
        kit.required(e["id"] in items, "Reviewed proposal missing or changed. Check your original rounds.")
        items[e["id"]]["decisions"].append(e)
    return ledger, entries, items


def select(items, prefix):
    ids = [uid for uid in items if uid.startswith(prefix)]
    kit.required(len(prefix) >= 12 and len(ids) == 1, "Use one unique ID of at least 12 characters")
    return ids[0]


def display(*parts):
    # Source readings may contain terminal escapes or direction controls.
    clean = "".join(c if unicodedata.category(c) not in {"Cc", "Cf"} else " "
                    for c in " ".join(parts))
    print(clean)


def show(uid, item):
    history = item["decisions"]
    state = history[-1]["action"] if history else "pending"
    print()
    display(f"{uid[:12]}  {state}  ·  {item['subject']}  ·  {item['date']}")
    display(f"  [{item['grade']}] {item['statement']}")
    display("  Reason:", item["reason"])
    display("  Challenge:", item["challenge"])
    for s in item["evidence"]:
        display(f"  {s['kind']} · {s['origin']} · {s['locator']}")
        display("    Reading:", s["reading"])
    display("  Rounds:", ", ".join(item["occurrences"]))
    for e in history:
        display(f"  {e['time']} {e['action']} · {e['reason']} · Revisit if {e['revisit']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--decide", metavar="ID")
    args = parser.parse_args()
    case = args.case.expanduser().resolve()
    kit.check_case(case)
    with kit.lock(case):
        ledger, entries, items = load(case)
        if args.decide is None:
            if not items:
                print("No saved proposals.")
            for uid, item in items.items():
                show(uid, item)
            return
        uid = select(items, args.decide)
        show(uid, items[uid])
        action = input("Decision (" + "/".join(ACTIONS) + "): ").strip()
        kit.required(action in ACTIONS, "Unknown decision")
        reason = input("Why? ").strip()
        revisit = input("What would change the decision? ").strip()
        kit.required(reason and revisit, "Give a reason and a condition for reconsidering")
        entries.append(dict(id=uid, time=kit.iso(kit.now()), action=action, reason=reason, revisit=revisit))
        kit.save(ledger, entries)
        print("Decision saved locally. No tree changes.")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt, OSError, ValueError) as error:
        sys.exit(f"Stopped. {error or 'Interrupted'}")
