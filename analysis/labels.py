"""Predict the dictionary letter without access to any unqueried spelling.
Fit conditional class frequencies within training folds. No inflected target is read."""
from model import *
from itertools import combinations
def cue(v,i):
    e=ends(i,plain(v))
    if not e or nv(v)==1:return '?'  # A one-vowel form can mask the distinction.
    return 'E' if idx(v)>nv(v)-e else 'S'
def keys(x,ids):
    # Only NS, gender, frequency and the specified cues are available.
    base=features(x.r['track'][0],x.r['gender'],x.r['rank'])
    heard=tuple((i,cue(x.r['track'][i],i)) for i in ids)
    if not heard:return base
    return [('all',),(heard,), (x.group,heard),(x.group,heard,base[2]),(x.group,heard,base[3]),(x.group,heard,base[4])]
def run(xs):
    rows=[x for x in xs if len(x.r['classes'])==1 and len(x.r['heads'])==1 and x.r['gender']!='?' and idx(x.r['heads'][0])==x.t[0]]
    groups={'all':rows,'top1000':[x for x in rows if x.r['rank']<=1000],
        'non-a':[x for x in rows if x.r['classes'][0]!='a'],
        'alternating':[x for x in rows if x.r['classes'][0][0] in 'cdef'],
        'A-end':[x for x in rows if x.group=='A-end']}
    out={k:dict(n=len(v),correct={}) for k,v in groups.items()}
    policies={'head':(), 'GS':(1,), 'NP':(6,), 'DP':(8,), 'GS+DP':(1,8), 'AS+DP':(3,8),
        'NP+DP':(6,8),'GS+NP+DP':(1,6,8),'byGroup':None}
    for label,ids in policies.items():
        for x in rows:
            queries=ids if ids is not None else ((3,6,8) if x.group=='A-end' else (1,6,8))
            x.lk=keys(x,queries)
        for f in range(5):
            counts=train([x for x in rows if x.fold!=f],lambda x:x.lk,lambda x:x.r['classes'][0])
            for x in rows:
                if x.fold!=f:continue
                p=scores(counts,x.lk);pred=max(p,key=p.get)
                x.r.setdefault('letterTest',{})[label]=pred
        for k,v in groups.items():
            out[k]['correct'][label]=sum(x.r['letterTest'][label]==x.r['classes'][0] for x in v)
    return out
