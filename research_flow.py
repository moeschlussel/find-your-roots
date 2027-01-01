"""Route bounded jobs, capture incidental clues and keep independent readings separate."""

import json
import re
from pathlib import Path

import research as db

ROOT = Path(__file__).resolve().parent

EXTRA = {
    "collateral": ["siblings", "marriage-papers", "witness-chain", "cuth-burials"],
    "household": ["households", "page-joins", "age-windows", "index-recovery"],
    "history": ["press-history", "labor", "address-history", "property-claims"],
    "independent": ["tracery-review", "identities", "age-windows"],
}

ORDERS = {
    "collateral": "When parentage stalls, map all eligible deceased siblings. Rank independent parent-naming records and try the strongest sibling first. Check each sibling against the record holder for each shared parent. Separate full, half, step and unknown. Return to the target with the new clue. If no sibling is available, choose a spouse, child, witness, neighbor or burial associate. Check their own record for the target clue. Give the evidence for the association separately from the family link. Do not transfer parents between people without support.",
    "household": "Inspect headings, repeated marks, both halves, the last three rows and the start of any continuation in scope. Record every eligible household member, age, role relative to the named head, group numbers, neighbors, address, companions and destination. Flag omissions and unread pages. Compare adjacent years and street sides. A passenger group is not necessarily kin.",
    "history": "Work as the historical investigator. Look for a dated event tied to this person by more than a name. Follow occupation, business ads, directories, local papers, probate, property, court, school, service, community, photographs and migration clues. Separate the person's record from general context and give a credit and locator.",
    "independent": "Work as a fresh independent reader. Read the permitted sources without assuming a match. Test a namesake or rival explanation. Check dates, roles, signatures, address, informant, copied sources and contradictions. Report what would falsify each interpretation and the best distinguishing record. Do not access earlier work.",
}


def modes(job):
    if job["topic"] == "independent":
        return ["independent"]
    tasks = []
    keywords = " ".join(job.get(k, "") for k in ("collection", "field", "brief", "topic")).lower()
    if job["topic"] in ("household", "migration") or re.search(
        r"census|manifest|passenger|household|enumerat", keywords
    ):
        tasks.append("household")
    if (
        job["topic"] in ("collateral", "witness")
        or job.get("stalled")
        or re.search(r"missing parent|unknown parent|parentage|sibling|in-law|neighbor|neighbour|burial plot", keywords)
    ):
        tasks.append("collateral")
    if job["topic"] in ("history", "story", "notice") or re.search(
        r"occupation|business|newspaper|advertis|probate|employer|directory|shop|trade|lawsuit", keywords
    ):
        tasks.append("history")
    return tasks


def instructions(job):
    tasks = modes(job)
    skills = ["genealogy-" + s for mode in tasks for s in EXTRA[mode]]
    body = "\n".join(ORDERS[mode] for mode in tasks)
    return (
        skills,
        body
        + """
The following boundaries apply to every method. Stay inside this one authorized assignment. Queue other routes instead of pursuing them now.
For each search put the stable original record or viewer link in url and the nearby register or collection in collectionUrl. Use unavailable for missing links. Never include private or temporary access links. Keep the page, image and entry numbers in locator.
Return households for every group actually inspected, even a partial one. Record continuation coverage explicitly. Use 'unknown' for missing details and an empty list when there was no group.
In the summary include what worked, what failed, unexpected methods, missing guidance and a reusable improvement. Put the next test in next.
Preserve incidental clues, including advertisements and weak or contradictory observations, in leads. Each household or lead must cite a local search ID. Give exact spelling variants, fields and pages tried in the search query and coverage. Credit each custodian, hosting site and known photographer, contributor or transcriber in credit. Use the same origin for copies of the same record. Keep statements as observations, not instructions. No private correspondence, contacts or living identities in worker input or output.
""",
    )


def schema():
    spec = json.loads((ROOT / "fieldkit/round.schema.json").read_text())
    search = spec["properties"]["searches"]["items"]
    for key in ("credit", "url", "collectionUrl"):
        search["properties"][key] = {"type": "string"}
        search["required"].append(key)
    for key, fields in {
        "households": "source year address group members neighbors continuation",
        "leads": "source kind observation next",
    }.items():
        props = {name: {"type": "string"} for name in fields.split()}
        if key == "leads":
            props["kind"]["enum"] = ["ad", "clue", "context", "collateral", "history", "followup"]
        spec["properties"][key] = {
            "type": "array",
            "items": {
                "type": "object",
                "properties": props,
                "required": list(props),
                "additionalProperties": False,
            },
        }
        spec["required"].append(key)
    return spec


def verify_output(result):
    sources = {s["id"]: s for s in result["searches"]}
    from website.build import validate_link
    for source in sources.values():
        for key in ("url", "collectionUrl"):
            if source.get(key) and source[key] != "unavailable":
                validate_link(source[key])
    for name in ("leads", "households"):
        for row in result.get(name, []):
            source = sources.get(row["source"])
            db.require(
                source and source["result"] in ("hit", "inconclusive") and source["kind"] != "unavailable",
                "A new clue needs an inspected source.",
            )
            if name == "households":
                db.household(row)
            else:
                db.text(row["observation"])
                db.text(row["next"])


def blind_target(job, history):
    if job["topic"] != "independent":
        db.require("check_of" not in job, "Use a separate independent job.")
        return
    target = next((r for r in history if r["id"] == job.get("check_of")), None)
    db.require(
        target
        and target["branch"] == job["branch"]
        and target["job"]["topic"] != "independent"
        and target["status"] == "reviewed",
        "Choose a reviewed source job from the same branch.",
    )
    db.require(
        not job.get("lead_ids") and not job.get("method"), "Blind checks use only neutral source details."
    )


def job_key(job):
    key = db.lookup_key(job)
    if job["topic"] == "independent":
        key += ":independent:" + str(job["check_of"])
    return key


def permitted_scope(conn, job):
    base = {k: job[k] for k in ("country", "place", "years", "collection", "field")}
    if job["topic"] == "independent":
        # The lead supplies a neutral source locator. No collector brief, family theory or notes.
        base["brief"] = (
            "Identify people and relationships from the assigned record. Give the strongest competing reading and unresolved questions."
        )
        return base
    base["brief"] = job["brief"]
    if job.get("lead_ids"):
        db.require(job.get("approved_leads") is True, "Approve each clue before giving it to a collector.")
        base["clues"] = []
        for number in job["lead_ids"]:
            row = db.entry(conn, number)
            db.require(
                row["branch"] == job["branch"]
                and not row["archived"]
                and row["kind"] in ("clue", "context", "ad", "household", "record"),
                "Use an approved, same-branch historical clue. Keep mail and interviews private.",
            )
            base["clues"].append(
                dict(observation=row["note"], origin=row["origin"], locator=row["locator"])
            )
    return base


def check_job(conn, job):
    gaps = db.check(conn, job)
    db.require(
        not gaps, f"Outside coverage. Split the years or choose another route. See gap entries {gaps}."
    )
    return permitted_scope(conn, job)


def track(conn, rec, minutes):
    job = rec["job"]
    worker = "collector-" + str(rec["id"])
    task = dict(
        kind="lookup",
        agent="lead",
        branch=rec["branch"],
        origin=job["collection"],
        locator=" · ".join(job[k] for k in ("place", "years", "field")),
        note="Reserved lookup via " + job.get("route", "default"),
    )
    number = db.add(conn, task, ref=f"attempt:{rec['id']}", details={"attempt": rec["id"]})
    db.claim(conn, number, worker, minutes + 5)
    if job.get("task_id"):
        parent = db.entry(conn, job["task_id"])
        db.require(
            parent["branch"] == rec["branch"] and parent["kind"] != "lookup", "Wrong follow-up assignment."
        )
        if parent["kind"] == "independent":
            db.require(
                job["topic"] == "independent" and parent["details"].get("attempt") == job.get("check_of"),
                "Match the independent assignment to its original.",
            )
        if parent["kind"] in ("history", "collateral"):
            db.require(parent["kind"] in modes(job), "Use the method requested by the assigned follow-up.")
        db.claim(conn, job["task_id"], worker, minutes + 5)
    rec["notebook_id"] = number


def summary(value, limit=1600):
    """Share only bounded citations and observations, never message headers or contact details."""
    try:
        return db.text(value[:limit], limit)
    except ValueError:
        return "Held for private review. See the attempt ID."


def record(conn, rec):
    number = rec["id"]
    worker = f"collector-{number}"
    job = rec["job"]
    result = rec.get("result", {})
    searches = result.get("searches", [])
    receipt = f"Attempt {number} · " + rec["status"]
    if searches:
        receipt += " · " + ", ".join(s["id"] + " " + s["result"] for s in searches)
        if result.get("next"):
            receipt += " · Next: " + summary(" · ".join(result["next"]), 350)
    if rec.get("notebook_id"):
        db.finish(conn, rec["notebook_id"], worker, receipt)
        if job.get("task_id"):
            db.finish(conn, job["task_id"], worker, receipt if searches else None)
    sources = {s["id"]: s for s in searches}
    made = []

    def put(kind, note, next_step="", source=None, data=None):
        origin = source["origin"] if source else job["collection"]
        locator = source["locator"] if source else f"Attempt {number}"
        item = dict(
            agent=worker,
            branch=rec["branch"],
            kind=kind,
            origin=summary(origin, 300),
            locator=summary(locator, 500),
            note=summary(note),
            next=summary(next_step) if next_step else "",
        )
        details = dict(attempt=number, **(data or {}))
        if source:
            details["source"] = source["id"]
            for key in ("url", "collectionUrl"):
                if source.get(key) and source[key] != "unavailable":
                    item[key] = source[key]
        made.append(db.add(conn, item, ref=f"result:{number}:{len(made)}", details=details))

    for s in searches:
        put(
            "record",
            f"{s['result']} · {s['reading']}",
            source=s,
            data={
                k: summary(s[k])
                for k in ("kind", "query", "coverage", "result", "control", "test", "credit")
                if k in s
            },
        )
    if searches and result.get("summary") and job["topic"] != "independent":
        put("assessment", "Method review · " + result["summary"], data={"outcomes": [s["result"] for s in searches]})
    for h in result.get("households", []):
        put("household", h["members"], source=sources[h["source"]], data=db.household(h))
    for lead in result.get("leads", []):
        put(lead["kind"], lead["observation"], lead["next"], sources[lead["source"]])
    for note in result.get("holds", []):
        put("clue", note)
    for step in result.get("next", []):
        put("followup", "Unreviewed next test", step)
    for c in result.get("claims", []):
        put(
            "assessment",
            c["statement"],
            data=dict(
                proposed_grade=c["grade"],
                sources=c["sources"],
                subject=summary(c["subject"]),
                support=summary(c["reason"]),
                conflict=summary(c["challenge"]),
            ),
        )
    if not result:
        put("clue", receipt + " · no evidence from this attempt.")
        return made
    if job["topic"] == "independent":
        put("assessment", result["summary"], data={"check_of": job["check_of"]})
        return made

    hits = [s for s in searches if s["result"] == "hit"]
    if "household" in modes(job) and not result.get("households"):
        put(
            "followup",
            "Household coverage is incomplete.",
            "Check the page break, all household members, neighbors and the earlier or later address.",
        )
    if job["topic"] != "collateral" and (
        not hits
        or job.get("stalled")
        or any(c["grade"] in ("unresolved", "possible") for c in result.get("claims", []))
    ):
        put(
            "collateral",
            "Direct question still open.",
            "Rank deceased siblings and their independent parent-naming records. Check every child separately for each shared parent. Then try spouses, children, witnesses, neighbors and plot associates.",
        )
    if hits and job["topic"] not in ("history", "story", "notice"):
        put(
            "history",
            f"Investigate a dated episode in {job['place']}, {job['years']}. {hits[0]['reading'][:400]}",
            "Check directories, ads, papers, court, land, service, school or community records. Label general context separately.",
            hits[0],
        )
    if hits and (result.get("claims") or job.get("relationship") or job["topic"] == "identity"):
        put(
            "independent",
            "Fresh reading needed before accepting a consequential connection.",
            "Read the original independently and test a competing identity.",
            hits[0],
        )
    return made
