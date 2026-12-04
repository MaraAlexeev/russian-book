"""Keep variants in the reference. Select one row per ranked spelling for scoring."""
from extract import *
CASES='nominative genitive dative accusative instrumental prepositional'.split()
SHORT='NS GS DS AS IS PS NP GP DP AP IP PP'.split()
CL="a b c d e f d′ f′ b′ f″".split()
BAD=set('dated archaic obsolete nonstandard proscribed poetic uncommon colloquial dialectal regional rare'.split())
G={'masculine':'m','feminine':'f','neuter':'n','м':'m','ж':'f','с':'n'}
def nv(w):return sum(c in V for c in w)
def idx(w):
    if nv(w)==1:return 1
    pos=[i for i,c in enumerate(w) if c=='ё' or (c in V and w[i+1:i+2]==A)]
    return nv(w[:pos[0]+1]) if len(pos)==1 else 0
def clean(w):
    w=w.lower().replace('\u0300','').replace('ё́','ё').strip()
    if not re.fullmatch('[а-яё́-]+',w) or w.endswith('ъ') or not idx(w):return ''
    return w.replace(A,'') if nv(w)==1 else w
def code(x):return x.replace("''","″").replace("'","′")
def zinfo(lines):
    heads=[];cl=[];g=[];flags=set()
    for l in lines:
        p=l.split()
        if len(p)<2:continue
        if not re.match(r'^(?:[мжс]о?(?=$|[,;/\-])|мн\.)',p[1]):continue
        h=clean(p[0].split('/')[-1].strip('*'))
        if h:heads.append(h)
        if p[1].startswith('мн.'):flags.add('plural entry');continue
        g.append(G[p[1][0]])
        if re.search(r' [0](?:$|[ ,;])',l[:30]):flags.add('indeclinable')
        if '<п ' in l:flags.add('adjectival')
        if '△' in l:flags.add('special forms')
        if 'П2' in l:flags.add('extra locative')
        if 'Р2' in l:flags.add('partitive')
        if '✧' in l:flags.add('phrase notes')
        if re.match(r"[1-8][°*]*[a-f]'*—",p[2] if len(p)>2 else ''):flags.add('plural restricted')
        if '△:' in l[:24] or '<п ' in l:continue
        for v in re.findall(r"(?<!\d)[1-8][°*]*([a-f]'*)(?![a-z])",l):
            if code(v) in CL:cl.append(code(v))
    return uniq(heads),uniq(cl),uniq(g),sorted(flags)
def uniq(x):return list(dict.fromkeys(x))
def parse(x):
    slots=[[] for _ in SHORT];gender=[];extra=[];loss=False
    for _,ts in x['c']:
        gender.extend(G[t] for t in ts if t in G)
    for a,ts in x['d']:
        t=set(ts)
        if t&BAD:continue
        cases=t&set(CASES)
        if not cases or not t&{'singular','plural'}:
            if 'locative' in t and re.search('[а-я]',a):extra.append(a)
            continue
        i=CASES.index(next(iter(cases)))+6*('plural' in t)
        v=clean(a)
        if v and v not in slots[i]:slots[i].append(v)
        elif not v and re.search('[а-яё]',a.lower()):loss=True
    gloss=' / '.join(x['g'][:2])[:180]
    return dict(word=x['w'],gender=uniq(gender),gloss=gloss,forms=slots,loc=uniq(extra),loss=loss)
def shortinst(vs):
    # Ignore only the predictable extended -ою/-ею counterpart with identical stress index.
    return [v for v in vs if not (plain(v).endswith(('ою','ею')) and any(plain(w)==plain(v)[:-1]+'й' and idx(w)==idx(v) for w in vs))]
def dataset():
    z=json.loads((C/'z.json').read_text());w=json.loads((C/'w.json').read_text())
    records=[]
    for r,(k,f) in enumerate(rank(),1):
        heads,cl,g,flags=zinfo(z.get(k,[]))
        entries=[parse(x) for x in w.get(k,[])]
        entries=[x for x in entries if any(x['forms']) or x['gloss']]
        entries.sort(key=lambda x:-sum(bool(v) for v in x['forms']))
        sets=[];loss=False
        for e in entries:
            if not any(e['forms']):continue
            cells=[shortinst(v) if i==4 else v for i,v in enumerate(e['forms'])]
            if cells not in sets:sets.append(cells)
            loss|=e['loss']
        genders=uniq(g+[t for e in entries if any(e['forms']) for t in e['gender']])
        sex=genders[0] if len(genders)==1 else '?'
        rec=dict(rank=r,key=k,ipm=round(f,2),heads=heads,classes=cl,gender=sex,flags=flags,entries=entries)
        records.append(rec)
        full=[s for s in sets if all(s) and plain(s[0][0])==k]
        if not sets and 'indeclinable' in flags and not cl:why='Indeclinable'
        elif not sets:why='No usable table'
        elif not full:why='Partial table'
        elif ('indeclinable' in flags and not cl) or len(set(v[0] for v in full[0]))==1:why='Indeclinable'
        elif 'adjectival' in flags or plain(full[0][8][0]).endswith(('ым','им')) and plain(full[0][11][0]).endswith(('ых','их')):why='Adjectival'
        elif len(sets)>1 or any(len(v)>1 for v in full[0]):why='Alternatives'
        elif loss:why='Unclear marking'
        else:why='Core'
        rec['status']=why
        if why in ('Core','Alternatives','Unclear marking'):
            rec['track']=[v[0] for v in full[0]]
    return records
if __name__=='__main__':
    d=dataset()
    for n in (100,500,1000,5000,10000):
        print(n,Counter(r['status'] for r in d[:n]),Counter(tuple(r['classes']) for r in d[:n]).most_common(11))
    for s in sorted(set(r['status'] for r in d)):
        print(s,', '.join(x['key'] for x in d if x['status']==s)[:160])
    print('unknown gender',sum(r['gender']=='?' and r['status']=='Core' for r in d))
