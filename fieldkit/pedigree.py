#!/usr/bin/env python3
"""Small offline GEDCOM triage and linked profile viewer. Does not modify the input."""
import argparse
import collections
import html
import re
from pathlib import Path

def audit(source, root):
    people, families, seen, flags = {}, {}, set(), []
    obj=None
    tag=""
    for line in source.read_text(encoding="utf-8-sig").splitlines():
        fields=line.strip().split(maxsplit=2)
        if len(fields)<2:
            continue
        level,t=fields[:2]
        value=fields[2] if len(fields)==3 else ""
        if level=="0":
            obj=None
            if t.startswith("@"):
                if t in seen: raise ValueError("Duplicate ID "+t)
                seen.add(t)
                if value in ("INDI","FAM"):
                    obj=collections.defaultdict(list)
                    (people if value=="INDI" else families)[t]=obj
            tag=""
        elif obj is not None:
            if level=="1":
                tag=t
                obj[t].append(value)
            elif level=="2" and t=="DATE" and tag in ("BIRT","DEAT"):
                obj[tag+"_DATE"].append(value)
            elif level=="2" and t=="PEDI" and tag=="FAMC" and obj[tag]:
                obj["role:"+obj[tag][-1]].append(value)
    if root not in people:
        raise ValueError("Choose an INDI ID including @ signs. Example: '@I1@'")
    up={k:set() for k in people}
    down={k:set() for k in people}
    graph={k:set() for k in people}
    labels=collections.defaultdict(list)
    for c,row in people.items():
        for fid in row["FAMC"]:
            if fid not in families:
                flags.append(c+" missing family "+fid)
            elif c not in families[fid]["CHIL"]:
                flags.append(c+" missing reciprocal CHIL in "+fid)
        for fid in row["FAMS"]:
            if fid not in families:
                flags.append(c+" missing spouse family "+fid)
    def year(pid,field):
        dates=people[pid][field+"_DATE"]
        m=re.fullmatch(r"(?:\d{1,2} )?(?:[A-Z]{3} )?(\d{4})",dates[0]) if dates else None
        return int(m[1]) if m else None
    for fid,f in families.items():
        parents=f["WIFE"]+f["HUSB"]
        children=f["CHIL"]
        ids=parents+children
        valid=[x for x in ids if x in people]
        for x in set(ids)-set(valid):
            flags.append(fid+" missing person "+x)
        for x in valid:
            graph[x].add(valid[0])
            graph[valid[0]].add(x)
        for c in children:
            if c not in people: continue
            if fid not in people[c]["FAMC"]: flags.append(c+" missing FAMC "+fid)
            for par in parents:
                if par not in people: continue
                up[c].add(par)
                down[par].add(c)
                role=", ".join(people[c]["role:"+fid]) or "type unstated"
                labels[c,par].append(f'{fid} · {role} · {len(f["SOUR"])} family-level citations')
                y,py,death=year(c,"BIRT"),year(par,"BIRT"),year(par,"DEAT")
                if y and py and not 12<=y-py<=75: flags.append(c+" check birth gap to "+par)
                if y and death and y>death+1: flags.append(c+" check parent death "+par)
    def reach(edges,ignore=None):
        found={root}
        queue=[root]
        for a in queue:
            for b in edges[a]:
                if b not in found and (a,b)!=ignore:
                    found.add(b)
                    queue.append(b)
        return found
    line=reach(up)
    disconnected=set(people)-reach(graph)
    incoming={pid:len(kids) for pid,kids in down.items()}
    queue=[i for i,d in incoming.items() if not d]
    for i in queue:
        for par in up[i]:
            incoming[par]-=1
            if incoming[par]==0: queue.append(par)
    if len(queue)!=len(people): flags.append("Cycle in recorded parent links. Review before using counts.")
    impact={(a,b):len(line-reach(up,(a,b))) if len(line)<=2000 else None
            for a in line for b in up[a]}
    return people,up,down,labels,impact,disconnected,flags

def build(source, root, path):
    p,up,down,labels,impact,detached,flags=audit(source,root)
    esc=html.escape
    anchors={k:f"p{i}" for i,k in enumerate(p)}
    def name(i):
        return esc(" · ".join(p[i]["NAME"] or [i]))
    def link(i):
        return f'<a href="#{anchors[i]}">{name(i)}</a>'
    out=['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Private pedigree review</title><style>
body{max-width:46rem;margin:auto;padding:2rem 5%;background:#faf7f0;color:#293931;font:17px/1.6 system-ui}
a{color:#23594e}article{margin:1em 0;padding:1.2em;background:white}article:target{outline:3px solid #b78547}
h1,h2,h3{font-family:Georgia,serif}small{color:#86421d}li{margin:.6em 0}</style>
<small>PRIVATE · CONTAINS UNREDACTED FAMILY DATA</small><h1>Which links need checking?</h1>''',
         f'<p>{len(p)} people · {len(detached)} outside the connected group · anchor {link(root)}</p>',
         '<p>Counts show how many people on this recorded ancestry would become unreachable if a link were removed. A family citation can refer to another event. Inspect the actual evidence for every step. Counts omitted above 2,000 reachable people.</p><ol>']
    for a,b in sorted(impact,key=lambda k:(-(impact[k] or 0),k)):
        count=impact[a,b]
        out.append(f'<li>{link(a)} → {link(b)} · {count if count is not None else "uncounted"} affected<br>'+esc(" / ".join(labels[a,b]))+'</li>')
    out.append('</ol><h2>Check these entries</h2>')
    out.extend('<p>'+esc(x)+'</p>' for x in flags)
    out.append('<h2>Profiles</h2>')
    for k,v in p.items():
        out.append(f'<article id="{anchors[k]}"><small>'+esc(k)+(' · detached group' if k in detached else '')+'</small><h3>'+name(k)+'</h3>')
        for tag,label in [('BIRT_DATE','Birth'),('DEAT_DATE','Death')]:
            if v[tag]: out.append(f'<p>{label} · '+esc(", ".join(v[tag]))+'</p>')
        for group,label in [(up,"Recorded parents"),(down,"Recorded children")]:
            out.append(f'<p>{label} · '+(" / ".join(link(i) for i in sorted(group[k])) or 'none listed')+'</p>')
        out.append('</article>')
    with path.open('x',encoding="utf-8") as f: f.write("\n".join(out)+"</html>")

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file",type=Path)
    ap.add_argument("root")
    ap.add_argument("output",type=Path)
    a=ap.parse_args()
    if a.output.resolve().is_relative_to(Path(__file__).resolve().parent):
        ap.error("Keep the private report outside this kit.")
    build(a.file,a.root,a.output)
