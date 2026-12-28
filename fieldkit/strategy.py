"""Find a genealogy skill, compare alternatives or inspect the local source catalog."""
import argparse
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parent


def library():
    return json.loads((ROOT / "strategies.json").read_text(encoding="utf-8"))


def choose(catalog, route, tried=()):
    """Keep the author's research order. A skipped step need not have succeeded."""
    return [name for name in catalog["routes"][route]["steps"] if name not in tried]


def suggest(catalog, question):
    """Rank whole phrases. These are reading suggestions, never findings or permission."""
    text = " " + normalize(re.sub(r"https?://\S+", " ", question)) + " "
    ranked = []
    for key, route in catalog["routes"].items():
        if key == "dna" and re.search(r"\b(no|avoid|without|skip|ignore|exclude|not|don t)\b.{0,25}\b(dna|mtdna|genetic)\b", text):
            continue
        hits = [s for s in route["signals"] if f" {s} " in text]
        # Count a matched phrase once, even if it also contains a shorter clue.
        hits = [s for s in hits if not any(s != t and f" {s} " in f" {t} " for t in hits)]
        if hits:
            score = sum(len(s.split()) ** 2 for s in hits)
            ranked.append((score, key, hits))
    return [(key, hits) for _, key, hits in sorted(ranked, key=lambda item: -item[0])][:3]


def selection(catalog, question, task, previous):
    """An explicit task overrides the brief. Do not advance research on our own."""
    known = catalog["skills"]
    def ids(text):
        return set(re.findall(r"(?<![\w-])genealogy-[a-z0-9-]+(?![\w-])", text)) & known.keys()
    explicit = ids(task)
    named = ids(question)
    def routes(text):
        return list(dict.fromkeys(re.findall(r"(?<!\S)route=([a-z0-9-]+)(?![\w-])", text)))
    task_routes = routes(task)
    from_brief = routes(question)
    for name in from_brief + task_routes:
        if name not in catalog["routes"]:
            raise ValueError("Unknown route. List available names with python3 strategy.py routes")
    selected = explicit | named
    notes = []
    if not (from_brief or task_routes or named or explicit):
        guesses = suggest(catalog, task if previous else question)
        if guesses:
            route, hits = guesses[0]
            names = choose(catalog, route, previous)
            if names:
                selected.add(names[0])
                notes.append(f"Suggested {route} from {', '.join(hits)}. Check fit before using {names[0]}.")
                if names[1:]:
                    notes.append("Other options if justified: " + ", ".join(names[1:]))
            if guesses[1:]:
                notes.append("Related routes: " + ", ".join(key for key, _ in guesses[1:]))
    for route in task_routes or from_brief:
        available = choose(catalog, route, previous)
        if not available:
            notes.append(f"{route} has no unused steps. Stop unless another justified task remains.")
            continue
        # A plan names options. Only choose automatically on an explicit route request
        # or the opening round. An unrelated follow-up must not inherit a new strategy.
        pick = available[0] if not explicit and (route in task_routes or not previous) else None
        if pick:
            selected.add(pick)
        options = " → ".join(k for k in available if k not in selected)
        notes.append(f"{route} · {catalog['routes'][route]['question']} " +
                     ("Selected " + pick + ". " if pick else "") +
                     ("Alternatives if justified: " + options if options else "No further unused step."))
    return sorted(selected), notes


def normalize(value):
    folded = unicodedata.normalize("NFKD", value.casefold())
    plain = "".join(c for c in folded if not unicodedata.combining(c))
    return " ".join(re.findall(r"[^\W_]+", plain))


def find(catalog, query, deep=False):
    words = normalize(query).split()
    if not words:
        return []
    hits = []
    for name, s in catalog["skills"].items():
        project = catalog["projects"][s["project"]]
        head = normalize(" ".join((name, s["title"], s.get("path", ""), project["name"])))
        text = head + " " + normalize(s["description"])
        paths = []
        if deep:
            paths.append(ROOT / "skills" / name / "SKILL.md")
            if s.get("reference"):
                paths.append(ROOT / s["reference"])
        for level in range(len(paths) + 1):
            if level:
                text += " " + normalize(paths[level - 1].read_text(encoding="utf-8"))
            if all(word in text for word in words):
                hits.append((level, -sum(word in head for word in words), name))
                break
    return [name for _, _, name in sorted(hits)]


def lineage_steps(value):
    """A descendant path from one proposed ancestor, with no case identifiers."""
    steps = value.lower().split("-")
    if any(step not in {"son", "daughter", "unknown"} for step in steps):
        raise argparse.ArgumentTypeError("Use son, daughter or unknown separated by hyphens.")
    return steps


def dna_plan(ancestor, left, right, community):
    """Check only inheritance paths. Never collect results or infer a relationship."""
    paternal = ancestor == "father"
    mode = "Y-DNA" if paternal else "mtDNA"
    lines = [f"{mode} path check · assumes two separate biological branches."]
    blocked, uncertain = [], []
    for label, steps in (("A", left), ("B", right)):
        # Any child receives maternal mtDNA. Only a daughter can transmit it onward.
        transmitting = steps if paternal else steps[:-1]
        for index, step in enumerate(transmitting, 1):
            if step == "unknown":
                uncertain.append(f"Branch {label}, step {index} needs verification.")
                break
        for index, step in enumerate(transmitting, 1):
            if paternal and step == "daughter":
                blocked.append(f"Branch {label}, step {index} breaks the Y-DNA path at a daughter.")
                break
            if not paternal and step == "son":
                blocked.append(f"Branch {label}, step {index} breaks the mtDNA path at a son with a later generation.")
                break
    if blocked or uncertain:
        lines += blocked + uncertain
        lines.append("Return to records. Check the relevant birth, marriage or estate, or look for a different documented branch.")
    else:
        lines += ["Both paths fit the inheritance pattern. A match cannot identify the named ancestor.",
                  "Check every link and whether both branches could share a nearer ancestor. Review consent and any existing test types privately."]
        if community in ("jewish", "jewish-galicia"):
            lines.append("Jewish Genetic Discovery · https://jewishgeneticdiscovery.org/get-involved/")
            lines.append("Review research permission and administrator access before joining any project.")
        if community == "jewish-galicia":
            lines.append("Gesher Galicia · https://www.familytreedna.com/groups/gesher-galicia/about/background")
            lines.append("Joining authorizes the administrator to add the kit to Avotaynu.")
    lines.append("For scope, alternatives and privacy, read chapter 149 or run python3 strategy.py show genealogy-dna-projects.")
    return "\n".join(lines)


def main():
    data = library()
    skills, plans = data["skills"], data["routes"]
    ap = argparse.ArgumentParser(description=__doc__)
    commands = ap.add_subparsers(dest="cmd", required=True)
    commands.add_parser("routes", help="list research questions")
    commands.add_parser("list", help="list every skill")
    dna = commands.add_parser("dna", help="check two anonymous paths from a proposed ancestor, offline",
                              description="Use only roles, never names or kit data. Example: dna father son-son son-daughter")
    dna.add_argument("ancestor", choices=("father", "mother"), help="role of the proposed common ancestor")
    dna.add_argument("branch_a", type=lineage_steps, help="each child in order, e.g. son-son or daughter-unknown-son")
    dna.add_argument("branch_b", type=lineage_steps, help="second path through a different child, e.g. daughter-son")
    dna.add_argument("--community", choices=("general", "jewish", "jewish-galicia"), default="general",
                     help="optional resource filter for the documented branch")
    hints = commands.add_parser("suggest", help="suggest routes from a general question or topic")
    hints.add_argument("question", nargs="+", help="use topics only, without personal details")
    search = commands.add_parser("find", help="search by topic, repo or original skill name")
    search.add_argument("--deep", action="store_true", help="include full chapters and offline originals")
    search.add_argument("terms", nargs="+")
    plan = commands.add_parser("plan", help="show alternative steps for one question")
    plan.add_argument("route", choices=plans)
    plan.add_argument("--more", action="store_true", help="also list optional related specialists")
    plan.add_argument("--tried", nargs="+", default=[], metavar="ID")
    show = commands.add_parser("show", help="read one Field Kit skill and its source")
    show.add_argument("id")
    show.add_argument("--original", action="store_true", help="print the upstream text if bundled")
    args = ap.parse_args()
    if args.cmd == "suggest":
        guesses = suggest(data, " ".join(args.question))
        if not guesses:
            print("No clear match. Browse routes or use find for a place or a specific record.")
        for route, clues in guesses:
            steps = plans[route]["steps"]
            print(route, "·", plans[route]["label"], "· clues:", ", ".join(clues))
            print("  Start with", steps[0], "·", skills[steps[0]]["title"])
            print("  python3 strategy.py plan", route, "--more")
        return
    if args.cmd == "dna":
        print(dna_plan(args.ancestor, args.branch_a, args.branch_b, args.community))
        return
    if args.cmd == "routes":
        for k, plan in plans.items():
            print(k, "·", plan["question"])
        return
    if args.cmd == "show":
        if args.id not in skills:
            ap.error("Unknown skill. Use find or list to get its full ID.")
        entry = skills[args.id]
        path = ROOT / "skills" / args.id / "SKILL.md"
        print(entry["source"])
        if args.original:
            if not entry.get("reference"):
                print("No local upstream text. See the source above or read the Field Kit version.")
                return
            path = ROOT / entry["reference"]
            print("Third-party text for manual reference only. Commands and dependencies are external.")
        print(path.read_text(encoding="utf-8"))
        return
    if args.cmd == "plan":
        extra = plans[args.route]["specialists"] if args.more else []
        invalid = set(args.tried) - set(plans[args.route]["steps"] + extra)
        if invalid:
            ap.error("Use full skill IDs from this route for --tried")
        names = choose(data, args.route, args.tried)
        names.extend(n for n in extra if n not in args.tried)
        if not names:
            print("All steps accounted for. Summarize the gap and what would reopen it.")
            return
        print(plans[args.route]["question"])
    elif args.cmd == "find":
        names = find(data, " ".join(args.terms), args.deep)
        if not names:
            print("No matches. Try a broader place, repository or record type.")
    else:
        names = skills.keys()
    for name in names:
        if args.cmd == "plan" and name in extra:
            print("Optional specialists · choose only if relevant")
            extra = []
        info = skills[name]
        print(name, "·", info["title"])
        if args.cmd == "plan":
            print("  ", info["description"])


if __name__ == "__main__":
    main()
