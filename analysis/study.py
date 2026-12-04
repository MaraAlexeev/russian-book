"""Reproduce all comparisons. Dictionary-only evaluation, with five grouped folds."""
from model import *
import numpy as np
from statistics import mean
import platform
import labels
import crosscheck
BANDS=(100,500,1000,2000,5000,10000)
SETS=[s for n in range(4) for s in combinations(range(1,12),n)]
def name(s):return '+'.join(SHORT[i] for i in s) or 'none'
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')))
def single_class(d):
    rows=[]
    for r in d:
        if len(r['classes'])!=1 or len(r['heads'])!=1 or r['gender']=='?' or r['status'] in ('Adjectival','Indeclinable'):continue
        w=r['heads'][0]
        rows.append(SimpleNamespace(r=r,fold=fold(r['key']),keys=features(w,r['gender'],r['rank']),fit=r['classes'][0]))
    for i in range(5):
        tr=[x for x in rows if x.fold!=i]
        layers=[train(tr,lambda x:x.keys[:n]) for n in [2,4,6]]
        nofreq=train(tr,lambda x:[k for j,k in enumerate(x.keys) if j!=3])
        for x in rows:
            if x.fold!=i:continue
            pred=['a']+[max(scores(c,x.keys[:n]),key=scores(c,x.keys[:n]).get) for n,c in zip([2,4,6],layers)]
            x.r['classGuess']=pred[-1]
            nofreq_p=scores(nofreq,x.keys)
            pred.append(max(nofreq_p,key=nofreq_p.get))
            x.correct=np.array([p==x.fit for p in pred])
    out={}
    for label,sel in [(str(n),[x for x in rows if x.r['rank']<=n]) for n in BANDS]+[('non-a',[x for x in rows if x.fit!='a'])]+[(c,[x for x in rows if x.fit==c]) for c in CL]:
        if sel:out[label]=dict(n=len(sel),correct=np.sum([x.correct for x in sel],axis=0).tolist(),classes=dict(Counter(x.fit for x in sel)))
    return out
def score(x,ids):
    m=maskof(ids);c=choose(x,m)
    return x.err[c]&~m,len(ids),int(len({x.v[b] for b in left(x,m)})==1 and not x.err[c])
def matrix(xs):
    # All fixed sets, plus a direct-copy baseline, a rule sequence, and entropy-based prompting.
    masks=np.array([maskof(s) for s in SETS],dtype=np.int32)
    bits=np.array([i.bit_count() for i in range(4096)])
    keys=list(map(name,SETS))+['copy','route','adapt1','adapt2','adapt3']
    errors=[];sizes=[];unique=[]
    for x in xs:
        es=np.array([x.err[c] for c in x.order],dtype=np.int32)
        costs=bits[es[:,None]&masks]
        best=es[costs.argmin(axis=0)]
        tails=[(copyerr(x),0,0),score(x,route(x))]+[score(x,adaptive(x,n)) for n in range(1,4)]
        errors.append(np.r_[best&~masks,[a for a,b,c in tails]])
        sizes.append(np.r_[bits[masks],[b for a,b,c in tails]])
        unique.append(np.r_[((costs==0)==(es[:,None]==0)).all(axis=0)&(best==0),[c for a,b,c in tails]])
    return keys,np.array(errors),np.array(sizes),np.array(unique),bits
def evaluate(xs,save=False):
    keys,E,N,U,bits=matrix(xs)
    # Pick the best fixed set at each size on other folds only, recomputing training priors there.
    nested=[[] for _ in range(3)]
    for f in range(5):
        trainrows=[x for x in xs if x.fold!=f]
        # Select sets by inner cross-validation. Both the outer and inner test groups stay out.
        inner={g:train([x for x in trainrows if x.fold!=g]) for g in range(5) if g!=f}
        totals=np.zeros(len(SETS),dtype=int);masks=np.array([maskof(s) for s in SETS])
        for x in trainrows:
            p=scores(inner[x.fold],x.keys)
            es=np.array([x.err[c] for c in sorted(x.v,key=lambda c:-p[c])])
            best=es[bits[es[:,None]&masks].argmin(axis=0)]
            totals+=(best&~masks)==0
        for n in range(1,4):
            j=max((j for j,s in enumerate(SETS) if len(s)==n),key=lambda j:totals[j])
            nested[n-1].append(j)
    folds=np.array([x.fold for x in xs])
    for n,choices in enumerate(nested,1):
        idx=np.array(choices)[folds];ii=np.arange(len(xs))
        E=np.c_[E,E[ii,idx]];N=np.c_[N,N[ii,idx]];U=np.c_[U,U[ii,idx]]
        keys.append('selected'+str(n))
    rankvec=np.array([x.r['rank'] for x in xs]);weights=np.array([x.r['ipm'] for x in xs])
    mobile=np.array([x.mobile for x in xs]);groups=np.array([x.group for x in xs])
    slices={str(n):rankvec<=n for n in BANDS}
    slices.update(moving=mobile,moving1000=mobile&(rankvec<=1000),top500hard=mobile&(rankvec<=500))
    for g in sorted(set(groups)):slices[g]=groups==g
    slices['A-end1000']=(groups=='A-end')&(rankvec<=1000)
    result={'foldChoices':[[keys[j] for j in a] for a in nested],'slices':{}}
    for label,ix in slices.items():
        n=int(ix.sum());w=weights[ix];ok=E[ix]==0
        exact=ok.sum(0);wrong=bits[E[ix]].sum(0);asked=N[ix].sum(0);unamb=U[ix].sum(0)
        wt=(w[:,None]*ok).sum(0)/w.sum()
        result['slices'][label]=dict(n=n,moving=int(mobile[ix].sum()),outside=sum(bool(x.err[x.fit]) for x,v in zip(xs,ix) if v),
            totalIpm=round(float(w.sum()),2),scores={k:dict(exact=int(exact[j]),wrong=int(wrong[j]),asked=int(asked[j]),unique=int(unamb[j]),weighted=round(float(wt[j]),6)) for j,k in enumerate(keys)})
    if save:
        # Cluster resampling describes sensitivity to sample composition, not model retraining.
        rng=np.random.default_rng(331)
        for label in ['10000','1000','moving']:
            ix=slices[label];prefix=[x.w[0][:4] for x,v in zip(xs,ix) if v]
            _,ids=np.unique(prefix,return_inverse=True);m=max(ids)+1
            show=['none','copy','DP','GS+DP','GS+NP+DP','AS+DP','route','adapt1','adapt2','adapt3','selected1','selected2','selected3']
            sums=np.zeros((m,len(show)+1));np.add.at(sums,ids,np.c_[np.ones(len(ids)),E[ix][:,[keys.index(k) for k in show]]==0])
            samples=[]
            for _ in range(1000):
                b=sums[rng.integers(0,m,size=m)].sum(0);samples.append(b[1:]/b[0])
            result['slices'][label]['intervals']={k:[round(float(v),5) for v in np.quantile(np.array(samples)[:,j],[.025,.975])] for j,k in enumerate(show)}
    return result
def main():
    OUT.mkdir(exist_ok=True,parents=True)
    d=dataset();classes=single_class(d)
    xs=[prepare(r) for r in d if r['status']=='Core']
    broad=[prepare(r) for r in d if 'track' in r]
    for group_rows in (xs,broad):
        for f in range(5):
            counts=train([x for x in group_rows if x.fold!=f])
            for x in group_rows:
                if x.fold==f:order(x,counts)
    for x in xs:
        info=diagnostics(x);x.r['test']=info
        info['codeCheck']=None if len(x.r['classes'])!=1 else x.err.get(x.r['classes'][0],1)==0
        info['predErrors']=[SHORT[i] for i in range(1,12) if x.err[x.order[0]]>>i&1]
        info['dpWrong']=bool(score(x,[8])[0]);info['pairWrong']=bool(score(x,[1,8])[0])
        info['tripleWrong']=bool(score(x,[1,6,8])[0])
        info['uniqueDP']=bool(score(x,[8])[2])
        info['fixedMisses']={name(ids):[i for i in range(1,12) if score(x,ids)[0]>>i&1] for ids in [(8,),(1,8),(1,6,8),(3,8)]}
    results=dict(status=dict(Counter(r['status'] for r in d)),head=classes,core=evaluate(xs,True),broader=evaluate(broad),
        inputs={n:hashlib.sha256((C/n).read_bytes()).hexdigest() for n in ['ru.gz','zal.zip','Freq2011.zip']},python=platform.python_version(),numpy=np.__version__)
    for n in BANDS:
        rows=d[:n];sub=[r for r in rows if r['status']=='Core']
        results['core']['slices'][str(n)].update(status=dict(Counter(r['status'] for r in rows)),
            coverage=sum(r['ipm'] for r in sub)/sum(r['ipm'] for r in rows),
            crossCheck=dict(Counter(str(r['test']['codeCheck']) for r in sub)),
            routeLength=dict(Counter(len(r['test']['cues']) for r in sub)))
    common=maskof([2,4,5,7,9,10,11])
    results['sameTargets']={}
    for label,sub in [('all',xs),('moving',[x for x in xs if x.mobile]),('first1000',[x for x in xs if x.r['rank']<=1000])]:
        results['sameTargets'][label]={name(ids):sum(not (x.err[choose(x,maskof(ids))]&common) for x in sub) for ids in [(),(8,),(1,8),(1,6,8),(3,8)]}
    results['spellings']={}
    for suf in ['ие','ание','ение','ость','тель','ник','ок','ец','ист','изм','ка','ота','ина','ство','ция']:
        sub=[r for r in d if r['key'].endswith(suf) and 'classGuess' in r]
        results['spellings'][suf]=dict(n=len(sub),classes=dict(Counter(r['classes'][0] for r in sub)),other=[r['key'] for r in sub if r['classes']!=['a']][:12])
    results['letters']=labels.run(xs)
    results['comparison']=crosscheck.run(d)
    results['inputs']['nouns.csv']=hashlib.sha256((C/'nouns.csv').read_bytes()).hexdigest()
    dump(OUT/'results.json',results);dump(OUT/'nouns.json',d)
    print(results['status'],results['core']['foldChoices'])
if __name__=='__main__':main()
