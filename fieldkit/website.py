"""Assemble a curated family edition locally. Python 3.10+, no dependencies."""
import argparse
import base64
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent

def require(ok,why):
    if not ok:
        raise ValueError(why)

def fields(obj,names,extra=""):
    required=set(names.split())
    require(isinstance(obj,dict) and required<=set(obj)<=required.union(extra.split()),"Check the fields for "+names)
    for k,v in obj.items():
        if k in ("people","links","sources","events"):
            require(isinstance(v,list),k+" must be a list")
        elif k in ("approved","deceased"):
            require(v is True,"Only explicitly approved material and confirmed deceased people can be included")
        else:
            require(type(v) is str and v.strip(),"Expected text for "+k)
            if k in ("id","parent","child","source","start"):
                require(re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,63}",v),"Use short stable IDs")
    return obj

def unique(rows):
    ids={p["id"] for p in rows}
    require(len(ids)==len(rows),"Duplicate ID")
    return ids

def load_edition(file):
    def object_hook(pairs):
        require(len(dict(pairs))==len(pairs),"Repeated JSON field")
        return dict(pairs)
    data=json.loads(file.read_text(encoding="utf-8-sig"),object_pairs_hook=object_hook)
    fields(data,"title edition start people links sources")
    for s in data["sources"]:
        fields(s,"id title locator reading approved","translation image alt url collectionUrl")
        for key in ("url","collectionUrl"):
            if key in s:
                from urllib.parse import urlsplit, parse_qsl
                parsed=urlsplit(s[key])
                require(parsed.scheme in ("http","https") and parsed.hostname and parsed.username is None
                        and not re.search(r"[\\\s\x00-\x1f]",s[key])
                        and not any(re.search("token|signature|session|password|^sig$|^auth$|api[_-]?key",k,re.I)
                                    for k,_ in parse_qsl(parsed.query,keep_blank_values=True)),
                        "Use a stable source link without credentials")
        require(("image" in s)==("alt" in s),"Supply both image and alt or neither")
    ids=unique(data["sources"])
    used=set()
    for p in data["people"]:
        fields(p,"id name years deceased approved summary story question events")
        for e in p["events"]:
            fields(e,"date place text source")
            used.add(e["source"])
    people=unique(data["people"])
    require(data["start"] in people and not people.intersection(ids),"Invalid starting person or overlapping IDs")
    edges={k:set() for k in people}
    parents={k:0 for k in people}
    for r in data["links"]:
        fields(r,"parent child source status approved")
        a,b=r["parent"],r["child"]
        require(a in people and b in people and b not in edges[a],"Missing person or duplicate relationship")
        require(r["status"] in ("possible","probable","supported"),"Check relationship status")
        edges[a].add(b)
        parents[b]+=1
        used.add(r["source"])
    require(used==ids,"Missing or unused source. Check every event and relationship.")
    todo=[x for x,n in parents.items() if n==0]
    for a in todo:
        for b in edges[a]:
            parents[b]-=1
            if parents[b]==0: todo.append(b)
    require(len(todo)==len(people),"Ancestry cycle")
    size=0
    for s in data["sources"]:
        if "image" in s:
            name=s["image"]
            require(re.fullmatch(r"[\w-]+\.(?:png|jpe?g)",name,re.I),"Choose a PNG or JPEG filename beside the input, without a path")
            path=file.parent/name
            require(not path.is_symlink() and path.is_file(),"Use a real local image")
            size+=path.stat().st_size
            require(size<=25000000,"Use smaller copies. Total image limit is 25 MB.")
            raw=path.read_bytes()
            png=name.lower().endswith(".png")
            require(raw.startswith(b"\x89PNG\r\n\x1a\n" if png else b"\xff\xd8\xff"),"Incorrect image format")
            s["image"]="data:image/"+("png" if png else "jpeg")+";base64,"+base64.b64encode(raw).decode("ascii")
    return data

def build(file,out):
    require(out.suffix.lower()==".html","Use a new .html output filename")
    require(not out.resolve().is_relative_to(ROOT.parent),"Keep real family editions outside the kit")
    data=load_edition(file)
    template=(ROOT/"website.template.html").read_text(encoding="utf-8")
    payload=json.dumps(data,ensure_ascii=True,separators=(",",":")).replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
    require(template.count("EDITION_DATA")==1,"Invalid template")
    with out.open("x",encoding="utf-8") as f:
        f.write(template.replace("EDITION_DATA",payload))
    print(f'Built {len(data["people"])} profiles and {len(data["sources"])} sources. Anyone with the file can read everything in it.')

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    try:
        build(args.input,args.output)
    except (ValueError,OSError) as err:
        parser.error(str(err))
