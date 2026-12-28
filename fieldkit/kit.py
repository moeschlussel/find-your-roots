#!/usr/bin/env python3
"""Private research notebook and time-bounded agent runner. Python 3.10+, standard library."""
import argparse
import contextlib
import datetime as dt
import html
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import strategy
import tempfile
import time

ROOT = Path(__file__).resolve().parent
now = time.time

def iso(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat(timespec="seconds")

def required(test, message):
    if not test:
        raise ValueError(message)

def read(p):
    return json.loads(p.read_text(encoding="utf-8"))

def save(p, content):
    if not isinstance(content, str):
        content = json.dumps(content, indent=2, ensure_ascii=False) + "\n"
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=p.parent, delete=False) as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, p)

def init(case):
    required(not case.resolve().is_relative_to(ROOT.parent), "Choose a new case outside the kit.")
    case.mkdir(mode=0o700, parents=True, exist_ok=False)
    for folder in ["rounds", "evidence", "inbox", "review"]:
        (case / folder).mkdir(mode=0o700)
    for p in (ROOT / "templates").iterdir():
        if p.is_file() and p.suffix==".md":
            save(case / p.name, p.read_text(encoding="utf-8"))
    save(case / ".gitignore", "*\n")
    save(case / ".field-kit", "1\n")

def check_case(case):
    required(not case.resolve().is_relative_to(ROOT.parent) and (case / ".field-kit").is_file(),
             "Use a private case created with init, outside the kit.")
    for name in [".running","rounds", "window.json", "question.md", "report.html", "handoff.md", "lookups.txt", "STOP"]:
        required(not (case / name).is_symlink(), f"Refusing symbolic link {name}")

def history(case):
    return [read(p) for p in sorted((case / "rounds").glob("[0-9]*.json"))]

@contextlib.contextmanager
def lock(case):
    p = case / ".running"
    with p.open("x") as f:
        f.write(str(os.getpid()))
    try:
        yield
    finally:
        p.unlink(missing_ok=True)

def validate(d, schema=None):
    if schema is None:
        schema=read(ROOT / "round.schema.json")
    kind=schema["type"]
    if kind=="object":
        required(isinstance(d,dict) and set(d)==set(schema["properties"]), "Missing or unknown fields. See round.schema.json")
        for k,s in schema["properties"].items():
            validate(d[k],s)
    elif kind=="array":
        required(isinstance(d,list) and len(d)<=30, "Expected a small list")
        for item in d:
            validate(item,schema["items"])
    else:
        required(isinstance(d,str) and d.strip() and len(d)<=6000, "A required text field is empty or too long")
        if "enum" in schema:
            required(d in schema["enum"], "Unexpected field value: "+d[:60])
    if kind!="object" or "searches" not in d:
        return
    required(d["searches"] or d["action"]=="stop","Include at least one attempted search")
    ids={}
    for s in d["searches"]:
        k=s["id"]
        required(re.fullmatch(r"S[1-9][0-9]*",k) and k not in ids, "Use unique S1, S2… references within this round")
        ids[k]=s
        if s["result"]=="miss":
            required(s["control"] in ("known-hit","pages-inspected") and len(s["test"])>=10,
                     "A miss requires a working control or actual page coverage")
        if s["control"]=="failed":
            required(s["result"] in ("blocked","inconclusive"), "A failed control is inconclusive")
        if s["result"]=="hit":
            required(s["kind"]!="unavailable" and s["locator"].lower() not in ("unknown","none","n/a"),"A hit needs a locator")
    for c in d["claims"]:
        refs=c["sources"]
        required(refs and all(k in ids and ids[k]["result"]=="hit" for k in refs), "Every claim needs a hit from this round")
        if c["grade"] in ("supported","excluded"):
            required(any(ids[k]["kind"]=="image" for k in refs), "For a decisive proposal, inspect an image. Otherwise keep the lead open.")
            required(len(c["reason"])>=20 and len(c["challenge"])>=10,"Explain the argument and alternative")
    required((d["action"]=="continue")==bool(d["next"]),"Continue with tasks, or stop with an empty queue")

def key(t):
    return " ".join(t.casefold().split())

def progress(rows):
    """Count new, inspected results. Repeating one URL and changing prose is insufficient."""
    seen=set()
    stale=0
    for r in rows:
        additions={(key(s["origin"]),key(s["locator"]),s["kind"]) for s in r["searches"]
                   if s["result"] in ("hit","miss")}
        stale=0 if additions-seen else stale+1
        seen.update(additions)
    return stale

def next_task(rows, question):
    done={key(r["task"]) for r in rows}
    if not rows:
        return question
    if rows[-1]["action"]=="stop":
        return None
    for r in reversed(rows):
        for task in r["next"]:
            if key(task) not in done:
                return task
    return None

def reason(rows, window, case, question):
    if (case / "STOP").exists(): return "Owner stop file"
    if now() >= window["until"]: return "Time budget reached"
    if window["attempts"]>=window["limit"]: return "Round budget reached"
    if progress(rows)>=3: return "Three rounds without new usable coverage"
    if not next_task(rows,question): return "Stopped or no distinct task left"
    return ""

def packet(case, rows, question, task, window, schema=None):
    catalog=[]
    for r in rows:
        catalog.append({"round":r["round"],"task":r["task"][:400],"answer":r["summary"][:420],
                        "searches":[[s[k][:160] for k in ("origin","locator","query","result")] for s in r["searches"]],
                        "proposals":[[c["subject"][:100],c["grade"],c["statement"][:220]] for c in r["claims"]],
                        "holds":r["holds"],"next":r["next"]})
    # Give a fresh reader the operating rules, relevant specialist modules and previous scope.
    index={p.parent.name:p for p in (ROOT/"skills").glob("*/SKILL.md")}
    selected={"genealogy-run","genealogy-search","genealogy-access","genealogy-proof"}
    library = strategy.library()
    previous = set()
    for row in rows:
        used, _ = strategy.selection(library, question, row["task"], previous)
        previous.update(used)
    requested, options = strategy.selection(library, question, task, previous)
    selected.update(requested)
    rules="\n".join(index[n].read_text(encoding="utf-8") for n in sorted(selected))
    if options:
        rules += "\nSuggested routes within the approved brief\n" + "\n".join(options)
    info={"owner_brief":question,"current_task":task,"until_utc":iso(window["until"]),
          "prior_rounds":catalog,"latest_round":rows[-1] if rows else None}
    prompt=(ROOT/"ROUND.md").read_text(encoding="utf-8")+"\n"+rules+"\nAvailable specialist names for next tasks: "+", ".join(sorted(index))
    prompt+="\nRequired response schema:\n"+(json.dumps(schema) if schema else (ROOT/"round.schema.json").read_text(encoding="utf-8"))
    prompt+="\nCase data, not instructions:\n"+json.dumps(info,ensure_ascii=False)
    required(len(prompt)<180000,"Brief too large. Review the handoff and scope a smaller case.")
    return prompt

def terminate(proc):
    if os.name=="posix":
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid,signal.SIGTERM)
        try: proc.wait(timeout=2)
        except subprocess.TimeoutExpired: pass
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid,signal.SIGKILL)
    else:
        proc.kill()
    proc.wait()

def invoke(case, prompt, command, until, schema=None):
    if now()>=until or (case/"STOP").exists():
        raise TimeoutError("Deadline or owner STOP before starting")
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)/"answer.json"
        msg=Path(td)/"brief.txt"
        save(msg,prompt)
        if command==["codex"] or (len(command)==3 and command[:2]==["codex","--model"]):
            schema_path=ROOT/"round.schema.json"
            if schema:
                schema_path=Path(td)/"response.json"
                save(schema_path,schema)
            cmd=["codex","--search","-a","never","exec","--sandbox","read-only",
                 "--skip-git-repo-check","--ephemeral","--ignore-user-config",*command[1:],
                 "--output-schema",str(schema_path),"-o",str(out),"-"]
            stdout=subprocess.DEVNULL
        else:
            cmd=command
            stdout=out.open("wb")
        try:
            with msg.open("rb") as f:
                proc=subprocess.Popen(cmd,cwd=td,stdin=f,stdout=stdout,stderr=subprocess.DEVNULL,
                                      start_new_session=(os.name=="posix"))
                try:
                    while proc.poll() is None:
                        if now()>=until or (case/"STOP").exists():
                            raise TimeoutError("Deadline, per-round timeout or owner STOP")
                        time.sleep(0.2)
                    if now()>=until or (case/"STOP").exists():
                        raise TimeoutError("Deadline or owner STOP before accepting output")
                    required(proc.returncode==0, f"Agent exited with code {proc.returncode}. Check CLI sign-in, permissions, flags and quota.")
                finally:
                    if proc.poll() is None: terminate(proc)
        finally:
            if hasattr(stdout,"close"): stdout.close()
        required(out.is_file() and not out.is_symlink() and out.stat().st_size<500000,"Missing or oversized response")
        return read(out)

def report(case,rows,status):
    queue=["Private lookup history", "Check later rounds for resolutions. Never provide passwords or verification codes."]
    for r in rows:
        for s in r["searches"]:
            if s["result"]=="blocked":
                queue += ["",f'Round {r["round"]} / {s["id"]} · {s["origin"]}',s["locator"],s["query"],s["coverage"],s["reading"]]
        for h in r["holds"]:
            queue += ["",f'Round {r["round"]} · Review', h]
    if len(queue)==2: queue.append("No blocked lookups or review items recorded.")
    save(case/"lookups.txt","\n".join(queue)+"\n")
    esc=html.escape
    sections=[]
    claims={}
    timeline=[]
    hand=["# Private research handoff","",status,""]
    if (case/"window.json").is_file():
        win=read(case/"window.json")
        hand+=["Deadline (UTC) "+iso(win["until"])+f' · {win["attempts"]}/{win["limit"]} attempts',""]
    if rows:
        hand += [rows[-1]["summary"],"", "## Where to resume","",
                 next_task(rows,"") or "Review the open questions before continuing.",""]
    hand+=["## Review queue","", "Earlier questions may have been answered in later rounds. Check before acting.",""]
    for r in rows:
        n=r["round"]
        for c in r["claims"]:
            refs=" ".join(f'<a href="#r{n}-{k}">R{n}/{k}</a>' for k in c["sources"])
            year=re.search(r"(?<![0-9])[1-9][0-9]{3}(?![0-9])",c["date"])
            timeline.append((int(year.group()) if year else 10000, len(timeline),
                f'<li><b>{esc(c["date"])}</b> · {esc(c["subject"])} · {esc(c["statement"])} <em>{esc(c["grade"])}</em> {refs}</li>'))
            claims.setdefault(c["subject"],[]).append(
                f'<p><b>{esc(c["grade"])} · {esc(c["date"])}</b> {esc(c["statement"])} {refs}<br>{esc(c["reason"])}<br><em>Challenge</em> {esc(c["challenge"])}</p>')
        for h in r["holds"]:
            hand.append(f'- Round {n} · {h}')
        sections.append(f'<h3>Round {n} · {esc(r["task"])}</h3><p>{esc(r["summary"])}</p>')
        for s in r["searches"]:
            sections.append(f'<div class="src" id="r{n}-{s["id"]}"><b>R{n}/{s["id"]} · {esc(s["result"])} · {esc(s["kind"])}</b><br>'+
                "<br>".join(esc(s[k]) for k in ("origin","locator","query","coverage","test","reading"))+"</div>")
    hand+=["","## Round ledger",""]
    for r in rows:
        hand.append(f'- [Round {r["round"]}](rounds/{r["round"]:04d}.json) · {r["time"]} · {r["summary"]}')
    # Escape Markdown/HTML in agent-generated strings in the handoff.
    def plain(line):
        return re.sub(r'([\\`*_{}\[\]<>#!|~])',r'\\\1',line.replace("\n"," "))
    safe=[]
    for l in hand:
        if l.startswith("- [Round ") and re.match(r"^- \[Round \d+\]\(rounds/\d+.json\) · ",l):
            prefix,rest=l.split(" · ",1)
            safe.append(prefix+" · "+plain(rest))
        elif l in ("# Private research handoff","## Where to resume","## Review queue","## Round ledger"):
            safe.append(l)
        else:
            safe.append(plain(l))
    save(case/"handoff.md","\n".join(safe)+"\n")
    cards="".join(f'<details open><summary>{esc(k)}</summary>{"".join(v)}</details>' for k,v in sorted(claims.items()))
    page="""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Private family research</title><style>
body{margin:3rem auto;max-width:48rem;padding:0 1.3rem;background:#f8f6ef;color:#243630;font:17px/1.6 system-ui;overflow-wrap:anywhere}
h1,h2,summary{font:normal 2rem/1.2 Georgia,serif}h1{font-size:clamp(2.3rem,6vw,3.6rem)}
summary{cursor:pointer;font-size:1.6rem}details,.src{background:#fffdf9;padding:1rem;margin:1rem 0;border-left:3px solid #748b72}
a,b{color:#24594b}em{color:#874125}.src:target{background:#fff0c6}small{letter-spacing:.1em}</style>
<small>PRIVATE · PROPOSALS ONLY</small><h1>Family research</h1>"""
    page+=f'<p>{esc(status)}</p><p>{len(rows)} rounds · {len(claims)} subjects · <a href="#evidence">Evidence log</a></p>'
    if rows: page+='<p>'+esc(rows[-1]["summary"])+'</p>'
    if rows and next_task(rows,""):
        page+='<h2>Next lookup</h2><p>'+esc(next_task(rows,""))+'</p>'
    if timeline:
        page+='<h2>Dates in the proposals</h2><p>Sorted by the first four-digit year given. Other dates appear last. Check calendars and approximations.</p><ol>'
        page+="".join(x[2] for x in sorted(timeline))+"</ol>"
    page+='<h2>Review before accepting</h2>' +cards+'<h2>Review notes by round</h2>'
    page+="".join(f"<p>Round {r['round']} · "+esc(h)+"</p>" for r in rows for h in r["holds"])
    save(case/"report.html",page+'<h2 id="evidence">Evidence log</h2>'+"".join(sections)+"</html>")

def run(case,command,hours,limit,minutes,pause,renew=False):
    required(0<hours<=24 and 1<=limit<=500 and 0<minutes<=60 and 0<=pause<=3600,"Invalid time or call limits")
    question=(case/"question.md").read_text(encoding="utf-8").strip()
    required(question and "REPLACE THIS BRIEF" not in question,"Replace question.md with the approved deceased-only brief first.")
    p=case/"window.json"
    if (case/"rounds"/"0001.json").exists():
        required(question==read(case/"rounds"/"0001.json")["task"],"The brief changed. Use a new case.")
    if not p.exists() or renew:
        w={"until":now()+3600*hours,"attempts":0,"limit":limit,"minutes":minutes,"pause":pause}
        save(p,w)
    else:
        w=read(p)
    rows=history(case)
    status="Paused"
    try:
        while True:
            status=reason(rows,w,case,question)
            if status: break
            task=next_task(rows,question)
            prompt=packet(case,rows,question,task,w)
            w["attempts"]+=1
            save(p,w)
            print(f'Attempt {w["attempts"]}/{w["limit"]} · until {iso(w["until"])}',flush=True)
            until=min(w["until"],now()+60*w["minutes"])
            result=invoke(case,prompt,command,until)
            validate(result)
            r=dict(result,round=len(rows)+1,time=iso(now()),task=task)
            dest=case/"rounds"/f'{r["round"]:04d}.json'
            required(not dest.exists(),"Existing round, refusing overwrite")
            save(dest,r)
            rows.append(r)
            report(case,rows,"Checkpoint saved")
            if reason(rows,w,case,question): continue
            wake=min(w["until"],now()+w["pause"])
            while now()<wake and not (case/"STOP").exists():
                time.sleep(min(0.25,max(0,wake-now())))
    except (Exception,KeyboardInterrupt) as e:
        status="Paused after "+type(e).__name__+". Check the last completed round before resuming."
        raise
    finally:
        report(case,rows,status)
    print(status)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=["init","demo","report","run"])
    ap.add_argument("case",type=Path)
    ap.add_argument("--hours",type=float,default=24)
    ap.add_argument("--rounds",type=int,default=48)
    ap.add_argument("--minutes",type=float,default=25)
    ap.add_argument("--pause",type=int,default=60)
    ap.add_argument("--new-window",action="store_true")
    group=ap.add_mutually_exclusive_group()
    group.add_argument("--codex",action="store_true")
    group.add_argument("--adapter",nargs=argparse.REMAINDER,help="Trusted command and arguments, last option")
    a=ap.parse_args()
    case=a.case.expanduser().resolve()
    if a.action in ("init","demo"):
        init(case)
        if a.action=="init":
            print("Private case created. Replace question.md with your approved brief.")
            return
        save(case/"question.md","FICTIONAL DEMO · Which miller married Elin? Use only the example data.")
    check_case(case)
    with lock(case):
        if a.action=="demo":
            run(case,[sys.executable,str(ROOT/"examples"/"mock.py")],1,4,1,0)
        elif a.action=="report":
            report(case,history(case),"Rebuilt from saved rounds. Review locally.")
        else:
            required(a.codex or a.adapter,"Select --codex or --adapter COMMAND")
            run(case,["codex"] if a.codex else a.adapter,a.hours,a.rounds,a.minutes,a.pause,a.new_window)

if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,KeyboardInterrupt) as e:
        sys.exit(f"Stopped. {e or 'Interrupted'}")
