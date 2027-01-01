"""Case-local research notebook. Independent writers can use it during a guide.py batch."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import time
import unicodedata

KINDS = {
    "email",
    "ad",
    "record",
    "interview",
    "context",
    "clue",
    "gap",
    "household",
    "collateral",
    "history",
    "independent",
    "followup",
    "lookup",
    "assessment",
}
TASKS = {"collateral", "history", "independent", "followup", "lookup"}
ACTIONS = (
    "add",
    "find",
    "claim",
    "release",
    "close",
    "archive",
    "restore",
    "delete",
    "gap",
    "check",
    "households",
    "origins",
)


def require(test, message):
    if not test:
        raise ValueError(message)


def norm(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def region(value):
    name = norm(value)
    return "united states" if name in ("us", "u.s.", "usa", "united states of america") else name


def alias(value):
    require(
        isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", value),
        "Use an anonymous lower-case ID.",
    )
    return value


def text(value, limit=1600):
    require(isinstance(value, str) and 0 < len(value.strip()) <= limit, "Use a short, nonempty note.")
    require(
        not re.search(
            r"[^\s@]+@[^\s@]+|https?://\S+\?\S*(?:token|signature|auth|key)=|"
            r"(?:\+\d[\d .()-]{8,}\d)|(?:^|\n)(?:from|to|cc|bcc|subject):",
            value,
            re.I,
        ),
        "Use a redacted clue, a speaker alias and a private locator. Omit contact details and message headers.",
    )
    return value.strip()


def span(value):
    m = re.fullmatch(r"(\d{4})(?:\s*[-–—]\s*(\d{4}))?", str(value).strip())
    if not m:
        return None
    lo, hi = int(m[1]), int(m[2] or m[1])
    require(lo <= hi, "Year range is reversed.")
    return lo, hi


def scope(job):
    return [
        region(job["country"]),
        norm(job["place"]),
        norm(job["collection"]),
        norm(job.get("route", "default")),
    ]


def lookup_key(job):
    return json.dumps([*scope(job), span(job["years"]) or norm(job["years"]), norm(job["field"])])


@contextmanager
def notebook(case):
    case = Path(case).resolve()
    require(
        (case / ".field-kit").is_file()
        and not case.is_relative_to(Path(__file__).resolve().parent)
        and not any((p / ".git").exists() for p in (case, *case.parents)),
        "Use a private case outside repositories.",
    )
    path = case / "research.sqlite3"
    for extra in ("", "-journal", "-wal", "-shm"):
        require(not Path(str(path) + extra).is_symlink(), "Use regular private case files.")
    if not path.exists():
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        except FileExistsError:
            pass
    db = sqlite3.connect(path, timeout=15)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA secure_delete=ON")
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS entries (
          id INTEGER PRIMARY KEY AUTOINCREMENT, branch TEXT, agent TEXT, kind TEXT,
          origin TEXT, locator TEXT, note TEXT, next_step TEXT, created INTEGER,
          status TEXT, owner TEXT, expires INTEGER, outcome TEXT, ref TEXT UNIQUE,
          details TEXT, archived INTEGER DEFAULT 0)""")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def add(db, item, *, ref=None, details=None):
    kind = item["kind"]
    require(kind in KINDS, "Unknown note type.")
    if ref:
        row = db.execute("SELECT id FROM entries WHERE ref=?", (ref,)).fetchone()
        if row:
            return row[0]
    status = "open" if item.get("next") or kind in TASKS else "logged"
    details = dict(details or {})
    for field in ("url", "collectionUrl"):
        if item.get(field):
            from website.build import validate_link
            validate_link(item[field])
            details[field] = item[field]
    args = (
        alias(item["branch"]),
        alias(item["agent"]),
        kind,
        text(item["origin"], 300),
        text(item["locator"], 500),
        text(item["note"]),
        text(item["next"]) if item.get("next") else "",
        int(time.time()),
        status,
        ref,
        json.dumps(details or {}, ensure_ascii=False),
    )
    return db.execute(
        """INSERT INTO entries
        (branch,agent,kind,origin,locator,note,next_step,created,status,ref,details)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        args,
    ).lastrowid


def entry(db, number):
    row = db.execute("SELECT * FROM entries WHERE id=?", (number,)).fetchone()
    require(row is not None, "Unknown entry.")
    result = dict(row)
    result["details"] = json.loads(result["details"])
    return result


def claim(db, number, owner, minutes=60):
    require(type(minutes) is int and 1 <= minutes <= 120, "Use a reservation of 1–120 minutes.")
    now = int(time.time())
    changed = db.execute(
        """UPDATE entries SET status='active',owner=?,expires=? WHERE id=?
        AND NOT archived AND (status='open' OR (status='active' AND expires<=?))""",
        (alias(owner), now + 60 * minutes, number, now),
    )
    require(changed.rowcount == 1, "Task unavailable. Check its owner, status or expiry.")


def finish(db, number, owner, outcome=None):
    changed = db.execute(
        """UPDATE entries SET owner=NULL,expires=NULL,status=?,outcome=?
        WHERE id=? AND status='active' AND owner=?""",
        ("done" if outcome else "open", outcome, number, alias(owner)),
    )
    require(changed.rowcount == 1, "Only the current worker may close or release a claim.")


def check(db, job):
    window = span(job["years"])
    conflicts = []
    if window:
        for row in db.execute("SELECT id,details FROM entries WHERE kind='gap' AND NOT archived"):
            gap = json.loads(row["details"])
            if gap["scope"] == scope(job) and max(gap["lo"], window[0]) <= min(gap["hi"], window[1]):
                conflicts.append(row["id"])
    return conflicts


def find(db, item):
    filters, values = ["id>?"], [int(item.get("after", 0))]
    for name in ("branch", "kind", "origin", "agent", "status", "owner"):
        if item.get(name):
            filters.append(name + "=?")
            values.append(item[name])
    if not item.get("archived"):
        filters.append("NOT archived")
    query = norm(item.get("query", ""))
    rows = []
    for row in db.execute("SELECT id FROM entries WHERE " + " AND ".join(filters) + " ORDER BY id", values):
        result = entry(db, row[0])
        if query in norm(json.dumps(result, ensure_ascii=False)):
            rows.append(result)
            if len(rows) >= min(200, max(1, int(item.get("limit", 50)))):
                break
    return rows


def operation(db, action, item):
    if action == "find":
        return find(db, item)
    if action == "origins":
        groups = {}
        for row in db.execute(
            "SELECT origin,id FROM entries WHERE kind='record' AND NOT archived AND branch=? ORDER BY id",
            (alias(item["branch"]),),
        ):
            groups.setdefault(norm(row["origin"]), []).append(row["id"])
        return groups
    if action == "households":
        rows = find(db, dict(item, kind="household", branch=alias(item["branch"]), limit=200))
        return sorted(rows, key=lambda r: r["details"].get("year", ""))
    if action == "check":
        return {"blocked_by": check(db, item)}
    if action == "gap":
        years = span(item["years"])
        require(years and item.get("route"), "Give the affected route and exact years.")
        details = dict(scope=scope(item), lo=years[0], hi=years[1])
        return entry(db, add(db, dict(item, kind="gap"), details=details))
    if action == "add":
        require(item["kind"] not in ("gap", "lookup"), "Use gap or the batch coordinator.")
        require(
            item["kind"] != "email" or item.get("approved_summary") is True,
            "Share only an approved, redacted mail summary.",
        )
        details = None
        if item["kind"] == "household":
            details = household(item)
        return entry(db, add(db, item, details=details))
    number = item["id"]
    row = entry(db, number)
    require(row["kind"] != "lookup", "The batch coordinator owns lookup receipts.")
    if action == "claim":
        claim(db, number, item["agent"], item.get("minutes", 60))
    elif action in ("close", "release"):
        finish(db, number, item["agent"], text(item["outcome"]) if action == "close" else None)
    elif action in ("archive", "restore", "delete"):
        require(row["status"] != "active", "Resolve the active assignment first.")
        if action == "delete":
            require(
                row["archived"]
                and item.get("confirm") is True
                and (row["agent"] == alias(item["agent"]) or item.get("owner_approved") is True),
                "Archive first. Confirm removal of your own note or obtain owner approval.",
            )
            require(not row["ref"], "Keep the research receipt. Archive it instead.")
            db.execute("DELETE FROM entries WHERE id=?", (number,))
            return {"deleted": number}
        db.execute("UPDATE entries SET archived=? WHERE id=?", (int(action == "archive"), number))
    else:
        raise ValueError("Unknown operation.")
    return entry(db, number)


def household(item):
    year = text(item["year"], 7)
    require(re.fullmatch(r"\d{4}|unknown", year), "Give the record year or unknown.")
    return dict(
        year=year,
        address=text(item["address"]),
        group=text(item["group"]),
        members=text(item["members"]),
        neighbors=text(item["neighbors"]),
        continuation=text(item["continuation"]),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("case", type=Path)
    args = parser.parse_args()
    item = json.load(sys.stdin)
    with notebook(args.case) as db:
        result = operation(db, args.action, item)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        raise SystemExit(f"Notebook paused: {exc}")
