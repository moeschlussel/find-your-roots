"""Private, read-only research aids. Never fetch family records or edit a tree."""
import argparse
import json
import re
import subprocess
import unicodedata
from pathlib import Path
from urllib.parse import urlencode


def siblings(case):
    """Each relation is relative to the record holder, never transitive."""
    anchor = case['holder']
    parents = case['parents']
    if not anchor or not case['citation'].strip() or not parents or not set(parents) <= {'mother', 'father'}:
        raise ValueError('Supply a holder, parent role(s) and a record locator')
    rows = []
    seen = {anchor}
    for child in case['siblings']:
        who = child['id']
        if not who or who in seen:
            raise ValueError('Use one distinct ID per child')
        seen.add(who)
        kind = child.get('shared', 'unknown')
        if kind not in ('both', 'mother', 'father', 'unknown', 'step', 'excluded'):
            raise ValueError('Unknown sibling status')
        for role, name in parents.items():
            prior = child.get('known', {}).get(role)
            basis = child.get('basis', '').strip()
            if kind in ('step', 'excluded') or kind in ('mother','father') and kind != role:
                state = 'do not transfer'
            elif not basis or kind == 'unknown' or not name or str(name).strip().lower() in ('','unknown','?','unidentified'):
                state = 'test shared parent'
            elif child.get('conflict') or prior and prior != name:
                state = 'resolve conflict'
            elif prior:
                state = 'compare sources'
            else:
                state = 'review proposed link'
            rows.append(dict(child=who, role=role, holder=anchor, holder_reading=name,
                             locator=case['citation'], sibling_basis=basis, state=state,
                             prior=prior, conflict=child.get('conflict'), next=child.get('next')
                             or 'Check this child’s birth or marriage against both parents and another household.'))
    return rows


def folded(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.casefold().replace('ł','l'))
                   if c.isalnum())


def variants(name):
    words = {name, folded(name), name.lower().replace('ü','ue').replace('ö','oe').replace('ä','ae')}
    for form in list(words):
        for prefix in ('sch','sz','sh'):
            if form.lower().startswith(prefix):
                words.update(p + form[len(prefix):] for p in ('sch','sz','sh'))
    for form in list(words):
        if form.startswith(('sch','sz','sh')):
            words.add(form.replace('ue','u'))
            words.add(form.replace('u','i'))
    return sorted(words)


def queue(data):
    """Rank possible routes. A shared parent never implies a second shared parent."""
    people = {p['id']:p for p in data['people'] if p.get('living') is False and not p.get('unsure')}
    result=[]
    for pid,p in people.items():
        parents=set(p.get('parents',[]))
        if len(parents)>=2 and not p.get('links'):
            continue
        routes=[]
        def suggested(a,b):
            return any(m['person']==b and m['type'] in ('sibling of','sister of','brother of')
                       for m in a.get('maybe',[]))
        for qid,q in people.items():
            if pid==qid:
                continue
            shared=parents.intersection(q.get('parents',[]))
            if not (shared or suggested(p,qid) or suggested(q,pid)):
                continue
            leads=[dict(parent=k, sources=q.get('recorded',{}).get(k,[]),
                        status=q.get('links',{}).get(k,'check original'))
                   for k in q.get('parents',[]) if k not in shared and k in people]
            routes.append(dict(sibling=qid, basis='shared parent in tree' if shared else 'unverified sibling lead',
                               shared=sorted(shared & people.keys()),check_only=leads,
                               next='Test sibling identity and full or half relationship. Check birth or marriage naming parents.'))
        routes.sort(key=lambda r:(-sum(bool(l['sources']) for l in r['check_only']),-len(r['check_only']),r['sibling']))
        result.append(dict(target=pid, routes=routes, next='Check ledger before trying the first independent record.'
                           if routes else 'Find siblings in household pages, births, notices, probate or passenger contacts.'))
    return sorted(result,key=lambda r:(not bool(r['routes']),r['target']))


def audit(data):
    people = {p['id']:p for p in data['people']}
    names, families, warnings = {}, {}, []
    for pid,p in people.items():
        def flag(kind, *refs):
            warnings.append([kind,pid,*refs])
        b,d = p.get('b'),p.get('d')
        if b and d and d[1] < b[0]:
            flag('death before birth')
        for event in p.get('events', []):
            year = event.get('year')
            if isinstance(year,int) and (b and year < b[0] or d and year > d[1] and event.get('kind') not in ('burial','probate','memorial')):
                flag('check event date',year)
        if b:
            for name in [p['name'],*p.get('also',[])]:
                key = folded(name),b[0]
                if key in names and names[key]!=pid:
                    flag('compare namesakes',names[key])
                names[key]=pid
        for parent in p.get('parents',[]):
            q=people.get(parent)
            if not q:
                flag('missing parent ID',parent)
                continue
            if b and q.get('b') and b[1] < q['b'][0]+12:
                flag('check parent age',parent)
            if b and q.get('d') and b[0]>q['d'][1]+1:
                flag('parent died before birth',parent)
            if not p.get('recorded',{}).get(parent) and parent not in p.get('sure',[]):
                flag('check parent citation',parent)
        for spouse in p.get('spouses',[]):
            q=people.get(spouse)
            if not q or pid not in q.get('spouses',[]):
                flag('check reciprocal spouse link',spouse)
            elif (b and q.get('d') and b[0]>q['d'][1]):
                flag('spouses never overlapped',spouse)
        for link,refs in p.get('recorded',{}).items():
            groups=set()
            for ref in refs:
                if 'sources' in data and ref not in data['sources']:
                    flag('check source ID',link,ref)
                group=data.get('origins',{}).get(ref) or data.get('sources',{}).get(ref,{}).get('url') or ref
                if group in groups:
                    flag('same record repeated',link,group)
                groups.add(group)
        birth=p.get('birth_iso')
        if not birth:
            from datetime import datetime
            try:
                birth=datetime.strptime((p.get('born') or '').split(',')[0],'%d %B %Y').date().isoformat()
            except ValueError:
                pass
        if len(p.get('parents',[]))==2 and birth:
            from datetime import date
            day=date.fromisoformat(birth)
            family=families.setdefault(tuple(sorted(p['parents'])),[])
            for other,when in family:
                if 2 < abs((day-when).days) < 210:
                    flag('check sibling spacing',other)
            family.append((pid,day))
    return warnings


def nyc(series, name, year):
    code,first,last={'birth':('5gq7-rgmv',1855,1909),'death':('797j-9xvg',1862,1948),
                     'marriage':('j62e-7maa',1866,1937)}[series]
    if not first<=year<=last:
        return {'coverage':'outside digitized index years'}
    value = name.upper().replace("'","''")
    field = str(year) if series=='death' else f"'{year}'"
    query = urlencode({'$where':f"upper(last_name)='{value}' AND year={field}"})
    return {'index':f'https://data.cityofnewyork.us/resource/{code}.json?{query}',
            'next':('Match both entries by borough, year and certificate number. ' if series=='marriage' else '')+
            'Read the original at https://a860-historicalvitalrecords.nyc.gov/ and cite the page. A miss does not establish absence.'}


def partner(county, year, number):
    if not 1866<=year<=1937:
        return {'coverage':'outside digitized index years'}
    query=urlencode({'county':county,'year':str(year),'number':number})
    return 'https://data.cityofnewyork.us/resource/j62e-7maa.json?'+query


def updates():
    projects=json.loads(Path(__file__).with_name('strategies.json').read_text())['projects']
    for key,p in projects.items():
        match=re.match(r'https://github.com/([\w.-]+/[\w.-]+)/tree/([a-f0-9]{40})',p.get('url',''))
        if not match:
            continue
        repo,old=match.groups()
        url='https://github.com/'+repo
        try:
            head=subprocess.check_output(['git','ls-remote',url+'.git','HEAD'],timeout=12,
                                         stderr=subprocess.DEVNULL,text=True).split()[0]
            yield [key,'current' if head==old else url+'/compare/'+old+'...'+head]
        except (OSError, subprocess.SubprocessError, IndexError):
            yield [key,'unavailable']


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    commands=cli.add_subparsers(dest='action',required=True)
    for cmd in ('siblings','queue','audit','variants'):
        commands.add_parser(cmd).add_argument('value')
    query=commands.add_parser('nyc')
    query.add_argument('series',choices=['birth','death','marriage'])
    query.add_argument('name')
    query.add_argument('year',type=int)
    pair=commands.add_parser('partner')
    pair.add_argument('county')
    pair.add_argument('year',type=int)
    pair.add_argument('number')
    commands.add_parser('updates')
    a=cli.parse_args()
    if a.action in ('siblings','queue','audit'):
        result=globals()[a.action](json.loads(Path(a.value).read_text()))
    elif a.action=='variants':
        result=variants(a.value)
    elif a.action=='partner':
        result=partner(a.county,a.year,a.number)
    elif a.action=='updates':
        result=list(updates())
    else:
        result=nyc(a.series,a.name,a.year)
    print(json.dumps(result,ensure_ascii=False,indent=2))
