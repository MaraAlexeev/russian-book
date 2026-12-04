"""Compare spelling-matched stress with an older, separately distributed lexicon.
No OpenRussian forms are included in the released files. This is a concordance check."""
from data import *
def run(d):
    import io
    lookup={r['key']:r for r in d if r['status']=='Core'}
    alt=defaultdict(lambda:[set() for _ in SHORT])
    names=[n+'_'+c for n in ('sg','pl') for c in ('nom','gen','dat','acc','inst','prep')]
    for row in csv.DictReader(io.StringIO((C/'nouns.csv').read_text()),delimiter='\t'):
        k=plain(row['bare'])
        if k not in lookup:continue
        for i,f in enumerate(names):
            for s in re.split('[,;/]',row[f] or ''):
                v=clean(s.replace("'",A))
                if v and plain(v)==plain(lookup[k]['track'][i]):alt[k][i].add(idx(v))
    stats=Counter()
    for k,r in lookup.items():
        shared=[];dif=[];multi=[]
        for i,(s,v) in enumerate(zip(alt[k],r['track'])):
            if s:
                shared.append(i)
                if len(s)>1:multi.append(i)
                if idx(v) not in s:dif.append(i)
        if shared:stats['any']+=1
        stats['cells']+=len(shared);stats['diffCells']+=len(dif);stats['ambigCells']+=len(multi)
        stats['all12']+=len(shared)==12
        stats['all12Match']+=len(shared)==12 and not dif
        stats['anyDiff']+=bool(dif)
        r['test']['comparison']=dict(shared=len(shared),differ=dif)
    return dict(stats)
