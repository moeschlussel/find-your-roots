"""Private, file-based tools for the conversation lead. Python 3.10+. No service required."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import re
import sys

from website import build
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "fieldkit"))
import kit
import strategy

need = kit.required
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
PLACES = {
    "cuba": ("Cuba", "cuth-latin-america"), "venezuela": ("Venezuela", "cuth-latin-america"),
    "united states": ("United States", "cuth-us-census"), "morocco": ("Morocco", "locality"),
    "south africa": ("South Africa", "cuth-africa"), "israel": ("Israel", "locality"),
}
TOPICS = {"grave": "cuth-burials", "photo": "photo-dating", "migration": "migration",
          "notice": "notices", "story": "press-history", "identity": "identities",
          "witness": "witness-chain", "place": "locality", "household": "households"}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def region(name):
    country = kit.key(name)
    if country in ("us", "u.s.", "usa", "united states of america"):
        country = "united states"
    return country


def route(job):
    country = region(job["country"])
    label, regional = PLACES.get(country, ("", "locality"))
    guide = (ROOT / "ROUTES.md").read_text(encoding="utf-8")
    lines = [line for line in guide.splitlines() if label and line.startswith("| "+label+" |")]
    if country == "south africa":
        lines.extend(line for line in guide.splitlines() if line.startswith("- **South Africa."))
    if not lines:
        lines.append("Identify the original office, historical district and coverage for the event first.")
    if job["topic"] == "grave":
        lines.append(guide.split("## From a death notice to a gravestone", 1)[1])
    skills = ["genealogy-" + TOPICS[job["topic"]], "genealogy-" + regional]
    if job.get("method"):
        skills.append(job["method"])
    return list(dict.fromkeys(skills)), "\n".join(lines)


def reserve(plan, state):
    """Validate the whole batch before any worker starts. Only the lead writes this ledger."""
    need(plan.get("approved") is True, "Confirm the branches, scope and limits first")
    need(type(plan["minutes"]) is int and 1 <= plan["minutes"] <= 60, "Set a 1–60 minute batch limit")
    need(type(plan["workers"]) is int and 1 <= plan["workers"] <= 6, "Choose 1–6 workers")
    need(type(plan["max_calls"]) is int and 1 <= plan["max_calls"] <= 500, "Set a total call limit")
    history = state["attempts"]
    if history:
        need(plan["max_calls"] <= state["limit"], "Use the existing approved ceiling")
    else:
        state["limit"] = plan["max_calls"]
    need(0 < len(plan["jobs"]) <= min(plan["workers"], plan["max_calls"]-len(history)),
         "Batch exceeds concurrency or remaining call budget")
    known = strategy.library()["skills"]
    covered = {r["key"]: r for r in history}
    need(not any(r["status"] == "reserved" for r in history), "Resolve interrupted reservations first")
    need(not any(r["status"] == "review" for r in history), "Lead must review the last batch first")
    batch = set()
    reservations = []
    for job in plan["jobs"]:
        need(SLUG.fullmatch(job["branch"]) and job["branch"] in plan["branches"], "Outside approved branch map")
        need(job["topic"] in TOPICS, "Unknown topic")
        need(all(isinstance(job[k], str) and 0 < len(job[k].strip()) <= 1600
                 for k in ("country", "place", "years", "collection", "field", "brief")), "Incomplete lookup")
        skills, location = route(job)
        need(all(x in known and x != "genealogy-dna-projects" for x in skills), "Use a permitted paper-record method")
        key = digest([region(job["country"])] + [kit.key(job[k]) for k in ("place", "years", "collection", "field")])
        need(key not in batch, "Overlapping assignments in this batch")
        batch.add(key)
        previous = covered.get(key)
        if previous:
            need(previous["status"] != "reserved" and job.get("changed", "").strip(),
                 "Already reserved or checked. Resolve the prior attempt or document a material change.")
        record = dict(id=len(history)+len(reservations)+1, key=key, branch=job["branch"],
                      job=job, methods=skills, status="reserved", time=kit.iso(kit.now()))
        if previous:
            record["follows"] = previous["id"]
        reservations.append((record, location))
    return reservations


def run_batch(case, state, plan, command):
    tasks = reserve(plan, state)
    need(not (case / "STOP").exists(), "Research paused")
    until = kit.now() + plan["minutes"] * 60
    packets = []
    for record, location in tasks:
        job = record["job"]
        # Do not pass the full case, branch map, other jobs or previous rounds to a collector.
        scope = {k: job[k] for k in ("brief", "country", "place", "years", "collection", "field")}
        prompt = kit.packet(case, [], json.dumps(scope, ensure_ascii=False),
                            " ".join(record["methods"]), {"until": until})
        packets.append((record, "Only the assigned collection and field are in scope. Return leads for the coordinator.\n"
                        + location + "\n" + prompt))
        state["attempts"].append(record)
    save_state(case, state)
    with concurrent.futures.ThreadPoolExecutor(max_workers=plan["workers"]) as pool:
        futures = {pool.submit(kit.invoke, case, prompt, command, until): rec for rec, prompt in packets}
        for f in concurrent.futures.as_completed(futures):
            rec = futures[f]
            try:
                result = f.result()
                kit.validate(result)
                rec["result"] = result
                rec["status"] = "review" if result["searches"] else "no coverage"
            except (OSError, ValueError, TypeError, KeyError, TimeoutError) as exc:
                rec.update(status="failed", error=type(exc).__name__)
            save_state(case, state)
    return [dict(id=r["id"], branch=r["branch"], status=r["status"],
                 findings=r.get("result")) for r, _ in tasks]


def load_state(case):
    path = case / "research-state.json"
    return kit.read(path) if path.exists() else dict(attempts=[], answers=[], offers=[], skipped=[])


def save_state(case, state):
    kit.save(case / "research-state.json", state)


def reviewed(case):
    data = kit.read(case / "case.json")
    build.validate(data)
    need(all(s.get("credit", "").strip() and s.get("locator", "").strip() for s in data["sources"]),
         "Add a credit and locator for every source")
    need(all(s.get("sources") for s in data["stories"]), "Link each story to its evidence")
    return data


def snapshot(data):
    """Compare content without storing another copy of the family's pictures in the log."""
    result = {}
    for field in ("people", "sources", "places", "stories", "routes", "questions", "events",
                  "relations", "partnerships", "tour"):
        rows = data.get(field, [])
        result[field] = sorted(digest(row) for row in rows)
    return result


def changes(current, previous):
    from collections import Counter
    result = {}
    for field, items in current.items():
        old, new = Counter(previous.get(field, [])), Counter(items)
        added, removed = sum((new-old).values()), sum((old-new).values())
        if added or removed:
            common = min(added, removed)
            result[field] = dict(added=added-common, removed=removed-common, changed=common)
    return result


def finish(state, milestone, data):
    """A user-facing idea is eligible only at a completed unit of work."""
    if milestone.get("keep_going") or milestone.get("no_suggestions"):
        return {}
    if milestone.get("stage") not in ("person", "branch", "question") or milestone.get("complete") is not True:
        return {}
    key = milestone["id"]
    need(SLUG.fullmatch(key), "Use a stable milestone ID")
    if any(o["id"] == key for o in state["offers"]):
        return {}
    if any(o["response"] == "pending" for o in state["offers"]):
        return {}
    current = snapshot(data) if data else {}
    previous = state.get("edition", {})
    delta = changes(current, previous)
    options = []
    if previous and delta and data and milestone.get("meaningful", True):
        options.append("update")
    elif data and not previous and any(s.get("people") for s in data["sources"]):
        options.append("website")
    if data and any(s.get("sources") and s.get("people") for s in data["stories"]):
        options.append("film")
    if data and any(r.get("source") for r in data["routes"]):
        options.append("map")
    if milestone.get("preferred") in options:
        options.insert(0, milestone["preferred"])
    if not options and milestone.get("invite_star", True) and milestone.get("useful") is True and not state.get("starOffered") and not state["skipped"]:
        options.append("star")
    for idea in options:
        if idea in state["skipped"] or (idea == "update" and not previous):
            continue
        version = digest(current)
        if any(o["idea"] == idea and o["version"] == version for o in state["offers"]):
            continue
        if idea == "star":
            state["starOffered"] = True
        offer = dict(id=key, idea=idea, version=version, response="pending")
        state["offers"].append(offer)
        return dict(offer, changes=delta if idea == "update" else {})
    return {}


def act(case, state, action, item):
    if action == "recognize":
        answer = item["answer"]
        need(answer in ("yes", "no", "unsure") and item["detail"].strip(), "Give an answer and the clue")
        entry = dict(candidate=item["candidate"], answer=answer, detail=item["detail"],
                     status={"yes":"family-confirmed", "no":"disputed", "unsure":"open"}[answer],
                     time=kit.iso(kit.now()))
        state["answers"].append(entry)
        return entry
    if action == "finish":
        if any(a["status"] in ("review", "reserved") for a in state["attempts"]):
            return {}
        return finish(state, item, reviewed(case) if (case/"case.json").exists() else None)
    if action == "respond":
        offer = next((o for o in state["offers"] if o["id"] == item["id"]), None)
        need(offer and offer["response"] == "pending", "No pending offer for that milestone")
        need(item["response"] in ("yes", "later", "skip"), "Choose yes, later or skip")
        offer["response"] = item["response"]
        if item["response"] == "skip":
            state["skipped"].append(offer["idea"])
        return offer
    if action == "review":
        rec = next((r for r in state["attempts"] if r["id"] == item["id"]), None)
        need(rec and rec["status"] == "review", "No pending result for this ID")
        need(item["assessment"].strip() and item["next"].strip(), "Record an assessment and a next step")
        rec.update(status="reviewed", assessment=item["assessment"], next_step=item["next"])
        return {"reviewed": rec["id"]}
    if action == "recover":
        rec = next((r for r in state["attempts"] if r["id"] == item["id"]), None)
        need(rec and rec["status"] == "reserved" and item.get("stopped") is True,
             "First confirm the interrupted worker has stopped")
        rec["status"] = "interrupted"
        return dict(id=rec["id"], status=rec["status"])
    data = reviewed(case)
    version = digest(data)
    if action == "preview":
        need(item.get("approved") is True, "Ask before building the private preview")
        target = case / ("preview-" + version[:12] + ".html")
        content = build.render(data)
        if target.exists():
            need(not target.is_symlink() and target.read_text(encoding="utf-8") == content,
                 "A different preview exists. Keep both editions separate.")
        else:
            with target.open("x", encoding="utf-8") as f:
                f.write(content)
        return {"private_preview": target.name, "version": version}
    need(action == "baseline" and item.get("adopted") is True and item["version"] == version,
         "Record only the exact edition the owner adopted")
    state["edition"] = snapshot(data)
    return {"baseline": version}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["init","plan","run","recognize","review","recover","finish","respond","preview","baseline"])
    parser.add_argument("case", type=Path)
    parser.add_argument("--approved-run", action="store_true")
    parser.add_argument("--model", help="Available collection model approved by the owner")
    args = parser.parse_args()
    case = args.case.resolve()
    need(not case.is_relative_to(ROOT) and not any((p/".git").exists() for p in (case, *case.parents)),
         "Choose a private location outside repositories")
    if args.action == "init":
        kit.init(case)
        return
    kit.check_case(case)
    need(not any((case/name).is_symlink() for name in ("research-state.json","case.json","session-plan.json")),
         "Use regular case files")
    with kit.lock(case):
        state = load_state(case)
        if args.action in ("plan", "run"):
            plan = kit.read(case/"session-plan.json")
            if args.action == "plan":
                result = [dict(branch=r["branch"], methods=r["methods"], guidance=g) for r,g in reserve(plan,state)]
            else:
                need(args.approved_run and args.model, "Confirm worker use and choose a supported model")
                result = run_batch(case, state, plan, ["codex","--model",args.model])
        else:
            result = act(case, state, args.action, json.load(sys.stdin))
        save_state(case, state)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise SystemExit(f"Paused: {exc}")
