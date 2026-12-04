"""Predict primary stressed vowel on supplied spellings. No gold classes enter form prediction."""
from data import *
from itertools import combinations
from math import log2
from types import SimpleNamespace
def fold(k):return int(hashlib.sha256(k[:4].encode()).hexdigest(),16)%5
def group(w,g):
    k=plain(w);end=k[-1]
    if end in 'ая' and g!='n':return 'A-end' if idx(w)==nv(w) else 'A-stem'
    if end in 'ое' or g=='n':return 'Neuter-end' if idx(w)==nv(w) else 'Neuter-stem'
    if g=='f' and end=='ь':return 'F-soft'
    return 'Consonant'
def features(w,g,r):
    k=plain(w);s=group(w,g);n=min(4,nv(w));final=idx(w)==nv(w)
    band=0 if r<=500 else 1 if r<=2000 else 2
    return [('all',),(s,),(s,final,n),(s,final,n,band),(s,final,k[-2:]),(s,final,k[-3:])]
def ends(i,w):
    # Count ending vowels from the supplied bare spelling, not from stress or class tags.
    if i==7 or (i==9 and not w.endswith(tuple('ыяаи'))):
        return int(w.endswith(('ов','ев','ей'))) if not w.endswith(('ий',)) else 0
    if i==10:return 2 if w.endswith(('ами','ями')) else 1
    if i in (8,11):return 1
    if i==4:
        if w.endswith(('ою','ею')):return 2
        return 1
    if i in (1,2,5):return 1
    return int(w[-1] in V)
def vectors(words,g,j):
    # Each candidate is a 12-position prediction. j is stressed vowel number in the headword.
    k=words[0];n=nv(k);stem0=n-ends(0,k)
    a_decl=k[-1] in 'ая' and g!='n'
    labels=CL[:6]+(['d′','f′'] if a_decl else ['b′','f″'] if k.endswith('ь') and g!='m' else [])
    out={}
    for c in labels:
        v=[]
        for i,w in enumerate(words):
            p=i
            if i==9:p=7 if w==words[7] and w!=words[6] else 6
            if i==3 and not a_decl:p=1 if w==words[1] and w!=k else 0
            m=nv(w);e=ends(p,w)
            if p==7 and w.rstrip('ьй')==words[6][:-1]:e=0
            if p==10 and w.endswith('ими'):e=2
            s=max(1,m-e)
            onend=(c[0] in 'bdf' if p<6 else c[0] in 'bc' if p==6 else c[0] in 'bcef')
            if (i==3 and c in ('d′','f′')) or (i==4 and c in ('b′','f″')):onend=False
            if onend and p==0 and not e and nv(words[1])-1<n:
                # A fleeting vowel can hide the ending pattern in the headword.
                q=j
            elif onend:q=max(1,m-e+1) if e else m
            elif c[0]=='f':q=1
            elif c[0]=='d':q=min(max(1,stem0),s)
            else:q=min(j,s)
            v.append(q)
        if v[0]==j:out[c]=tuple(v)
    return out
def prepare(r):
    track=r['track'];w=tuple(map(plain,track));truth=tuple(map(idx,track));g=r['gender']
    vs=vectors(w,g,truth[0])
    assert vs and all(truth),(r['key'],truth)
    err={c:sum(1<<i for i,(u,v) in enumerate(zip(vec,truth)) if u!=v) for c,vec in vs.items()}
    best=min(err,key=lambda c:err[c].bit_count())
    return SimpleNamespace(r=r,w=w,t=truth,v=vs,err=err,fit=best,keys=features(track[0],g,r['rank']),fold=fold(w[0]),group=group(track[0],g),mobile=len(set(truth))>1)
def train(rows,features=lambda x:x.keys,target=lambda x:x.fit):
    counts=defaultdict(Counter)
    for x in rows:
        for key in features(x):
            counts[key][target(x)]+=1
    return counts
def scores(counts,keys):
    # Back off sparse ending and frequency groups to coarser estimates.
    p={c:1/len(CL) for c in CL}
    for i,k in enumerate(keys):
        cnt=counts.get(k,{})
        weight=(1,15,15,35,18,12)[i];den=sum(cnt.values())+weight
        p={c:(cnt.get(c,0)+weight*p[c])/den for c in CL}
    return p
def order(x,counts):
    p=scores(counts,x.keys)
    x.order=sorted(x.v,key=lambda c:-p[c])
    x.p=p
def choose(x,mask):
    return min(x.order,key=lambda c:(x.err[c]&mask).bit_count())
def maskof(ids):return sum(1<<i for i in ids)
def left(x,mask):
    n=min((x.err[c]&mask).bit_count() for c in x.order)
    return [c for c in x.order if (x.err[c]&mask).bit_count()==n]
def adaptive(x,budget=3):
    ids=[];mask=0
    for _ in range(budget):
        opts=left(x,mask)
        if len({x.v[c] for c in opts})<=1:break
        def gain(i):
            cnt=Counter()
            for c in opts:cnt[x.v[c][i]]+=x.p[c]
            n=sum(cnt.values())
            return -sum(a/n*log2(a/n) for a in cnt.values())
        # Prefer common, easy-to-elicit forms in an information tie.
        i=max([1,6,8,3,4,7,2,5,10,11,9],key=lambda i:round(gain(i),10) if not mask>>i&1 else -1)
        ids.append(i);mask|=1<<i
    return tuple(ids)
def route(x):
    # A fixed, teachable order based on the headword; stop once all surviving templates agree.
    seq={'A-end':[8,3,6],'A-stem':[8,6],'Neuter-end':[8,6],'Neuter-stem':[8,6],
         'F-soft':[8,1,6,4],'Consonant':[8,1,6,4]}[x.group]
    ids=[]
    for i in seq:
        opts=left(x,maskof(ids))
        if len({x.v[c] for c in opts})<=1:break
        if len({x.v[c][i] for c in opts})>1:ids.append(i)
    return tuple(ids)
def copyerr(x):
    return maskof(i for i in range(12) if min(x.t[0],nv(x.w[i]))!=x.t[i])
def accented(w,j):
    if nv(w)==1:return w
    for i,c in enumerate(w):
        if c in V:
            j-=1
            if j==0:return w[:i+1]+A+w[i+1:]
def diagnostics(x):
    ids=route(x);mask=maskof(ids);c=choose(x,mask)
    err=x.err[c]
    trace=[]
    for n in range(len(ids)+1):
        m=maskof(ids[:n])
        trace.append([b for b in CL if b in x.err and not (x.err[b]&m)])
    return dict(group=x.group,moves=x.mobile,cues=list(ids),model=c,remaining=left(x,mask),
        trace=trace,
        misses=[i for i in range(12) if err>>i&1],outside=bool(x.err[x.fit]),
        adaptive=list(adaptive(x)),first=x.order[0],firstWrong=bool(x.err[x.order[0]]))
