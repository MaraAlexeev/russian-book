"""Exploratory follow-up. Never changes the original scores. Run from the project root."""
from model import *

# Hand-coded, illustrative semantic groups, by a familiar sense of each spelling.
# Selection was made after seeing some examples. Do not treat them as blind labels.
SEM={
'Animals':'барс бык вол грач дог дрозд еж зверь змей жук зубр карп кит клещ клоп кот краб крот лещ лис морж пес слон сом тигр червь шмель як',
'Materials and foods':'борщ воск газ гель гипс грунт дым жир ил йод кварц квас клей корм крем лак лед мед мел мех пар пот прах пух рис ром снег сок спирт суп сыр фарш хром цинк чай шелк шлак яд',
'Body parts':'бок глаз горб зад клык клюв лоб мозг нерв нос пах перст пуп рог рот торс ус хвост хрящ чуб',
'Kin':'брат внук зять муж сын тесть',
}
TAGS={k:g for g,ws in SEM.items() for k in ws.split()}
# The following is commentary on the residuals, never an input to a prediction.
CASES_BY_THEME={
'Genitive plural':'земля семья сестра медсестра свинья овца кольцо масло кружево',
'Plural stem':'гражданин согражданин озеро знамя колос обод ребеночек',
'Half expressions':'полгода полчаса полвека полсотни полмиллиона полметра',
'Check the entry':'мечта дитя'}
THEME={k:g for g,ws in CASES_BY_THEME.items() for k in ws.split()}
def inserted(w):
    """Spelling proxy. Remove one о/е from GP to recover NP minus its final vowel."""
    np,gp=w[6],w[7]
    if not np.endswith(('ы','и','а','я')):return False
    if gp.endswith(("ов","ев","ей")) and not (np.endswith("ьи") and gp.endswith("ей")):return False
    strip=lambda s:s.replace('ь','').replace('й','')
    a,b=strip(np[:-1]),strip(gp)
    return len(b)==len(a)+1 and any(c in 'ое' and b[:i]+b[i+1:]==a for i,c in enumerate(b))
def half(w):
    return w[0].startswith('пол') and not w[0].startswith('полу') and w[1].startswith('полу')
def modifiers(w,known,ask_gp):
    """Apply proposals using only bare spellings, requested accents."""
    out={}
    if 8 in known and known[8]<nv(w[8]):
        q=known[8]
        out['plural']={i:min(q,nv(w[i])) for i in range(6,12)}
    if inserted(w):
        out['vowel']={i:nv(w[7]) for i in ([7,9] if w[9]==w[7] else [7])}
        if ask_gp:
            out['ask']={i:known[7] for i in out['vowel']}
    if half(w):
        # Ask for GS as a new anchor for the expanded base.
        assert 1 in known
        out['half']={i:known[1] for i in range(1,6) if w[i].startswith('полу')}
        if 6 in known and 8 in known:
            out['half'].update({6:known[6],8:known[8],10:known[8],11:known[8]})
            out['half'][7]=min(known[8],nv(w[7]))
            out['half'][9]=known[6] if w[9]==w[6] else out['half'][7]
    return out
def comp(rows,methods):
    out=Counter(tested=0,applied=0,rescued=0,spoiled=0,exact=0,extra=0,errors=0)
    bad=[];good=[];spoiled=[]
    for r in rows:
        w=r.w;v=list(r.old);given=r.cues|{0}
        if 'half' in methods and 'half' in r.mods:given.add(1)
        if 'ask' in methods and 'ask' in r.mods:given.add(7)
        for m in methods:
            for i,j in r.mods.get(m,{}).items():v[i]=j
        assert given<=r.known.keys()
        out['tested']+=1;out['applied']+=any(m in r.mods for m in methods)
        out['extra']+=len(given-r.cues-{0})
        was=all(r.old[i]==r.t[i] for i in range(12) if i not in r.cues)
        errors=sum(v[i]!=r.t[i] for i in range(12) if i not in given)
        now=errors==0
        if methods==['plural','half','ask']:
            out['givenOnly']+=all(r.old[i]==r.t[i] for i in range(12) if i not in given)
        out['errors']+=errors;out['exact']+=now
        if not now:bad.append(w[0])
        if was and not now:out['spoiled']+=1;spoiled.append(w[0])
        if not was and now:out['rescued']+=1;good.append(w[0])
    return dict(out,good=good,bad=bad,spoiledWords=spoiled)
def semantics(d):
    # Predict the letter on all eligible one-syllable masculine headwords.
    rows=[r for r in d if 'classGuess' in r and r['gender']=='m' and nv(r['key'])==1]
    assert set(TAGS)<=set(r['key'] for r in rows)
    result={};guess={}
    for g in [*SEM,'Other','All']:
        selected=[r for r in rows if g=='All' or TAGS.get(r['key'],'Other')==g]
        result[g]=dict(n=len(selected),classes=dict(Counter(r['classes'][0] for r in selected)))
    # Same train/test partitions and full training population as the original
    # wider headword test. Update its probability distribution with the
    # tagged group's counts, giving the pre-existing estimate weight ten.
    pool=[SimpleNamespace(keys=features(r['heads'][0],r['gender'],r['rank']),fit=r['classes'][0],fold=fold(r['key'])) for r in d if 'classGuess' in r]
    for f in range(5):
        tr=train([x for x in pool if x.fold!=f])
        cells=defaultdict(Counter)
        for r in rows:
            if fold(r['key'])!=f and r['key'] in TAGS:cells[TAGS[r['key']]][r['classes'][0]]+=1
        for r in rows:
            k=r['key']
            if fold(k)!=f:continue
            p=scores(tr,features(r['heads'][0],r['gender'],r['rank']))
            assert max(p,key=p.get)==r['classGuess']
            cnt=cells[TAGS.get(k)]
            guess[k]=max(CL,key=lambda c:10*p[c]+cnt[c])
    for g in result:
        sub=[r for r in rows if g=='All' or TAGS.get(r['key'],'Other')==g]
        result[g].update(before=sum(r['classGuess']==r['classes'][0] for r in sub),after=sum(guess[r['key']]==r['classes'][0] for r in sub))
    return result,{k:guess[k] for k in TAGS}
def setup(x,model,cues):
    x.old=x.v[model];x.cues=set(cues)
    x.known={i:x.t[i] for i in x.cues|{0}}
    if half(x.w):x.known[1]=x.t[1]
    ask=inserted(x.w) and x.group in ('A-end','Neuter-end')
    if ask:x.known[7]=x.t[7]
    x.mods=modifiers(x.w,x.known,ask)
    return x

def rerun_extra(d,core):
    # Use the first listed usable variant. Train only on core entries outside the fold.
    other=[prepare(r) for r in d if 'track' in r and 'test' not in r]
    for f in range(5):
        tr=train([x for x in core if x.fold!=f])
        for x in other:
            if x.fold==f:
                order(x,tr)
                cues=route(x)
                setup(x,choose(x,maskof(cues)),cues)
    return {name:comp(other,ms) for name,ms in [('original',[]),('plural',['plural']),('extended',['plural','half','ask'])]}

def run(d):
    xs=[];groups={};notes={};stats={}
    for r in d:
        if 'test' not in r:continue
        t=r['test'];x=setup(prepare(r),t['model'],t['cues']);xs.append(x)
        if t['misses']:
            notes[r['key']]=dict(theme=THEME[r['key']],transfer='plural' in x.mods,
                insert=inserted(x.w),prefix=half(x.w))
    assert set(notes)==set(THEME)
    for name,ms in [('original',[]),('plural',['plural']),('vowel',['vowel']),('half',['half']),('combined',['plural','half']),('ask',['ask']),('extended',['plural','half','ask'])]:
        stats[name]=comp(xs,ms)
    for name,sel in [('all',xs),('aEnd',[x for x in xs if x.group=='A-end']),('aStem',[x for x in xs if x.group=='A-stem']),('neuterEnd',[x for x in xs if x.group=='Neuter-end']),('neuterStem',[x for x in xs if x.group=='Neuter-stem'])]:
        groups[name]={}
        for yes in (True,False):
            sub=[x for x in sel if inserted(x.w)==yes]
            groups[name][str(yes)]=dict(n=len(sub),gpMiss=sum(x.old[7]!=x.t[7] for x in sub),last=sum(x.t[7]==nv(x.w[7]) for x in sub))
    sem,pred=semantics(d)
    # Compare masculine monosyllables within the core.
    # For animacy use spelling identity only where AP distinguishes NP and GP.
    strata={}
    for x in xs:
        r=x.r
        if r['gender']!='m' or nv(x.w[0])!=1 or not r.get('classGuess'):continue
        ap=x.w[9]
        typ='ambiguous' if x.w[6]==x.w[7] else 'genitive' if ap==x.w[7] else 'nominative' if ap==x.w[6] else 'other'
        for k in [typ,typ+' / '+TAGS.get(r['key'],'Other'),('top1000' if r['rank']<=1000 else 'later')]:
            strata.setdefault(k,Counter())[r['classes'][0]]+=1
    length={}
    for band in ('top','later'):
        for n in (1,2,3):
            sub=[r for r in d if 'classGuess' in r and (r['rank']<=1000)==(band=='top') and min(3,nv(r['key']))==n]
            length[band+str(n)]=[sum(r['classGuess']!=r['classes'][0] for r in sub),len(sub)]
    flags=[x for x in xs if 'special forms' in x.r['flags']]
    return dict(alternatives=rerun_extra(d,xs),length=length,special=[sum(bool(x.r['test']['misses']) for x in flags),len(flags)],notes=notes,tests=stats,insertion=groups,semantics=sem,meaning=TAGS,meaningGuess=pred,strata=strata,
                inserted=[x.w[0] for x in xs if inserted(x.w)],transfer=[x.w[0] for x in xs if 'plural' in x.mods])
if __name__=='__main__':
    data=run(json.loads((OUT/'nouns.json').read_text()))
    (OUT/'oddballs.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
    for k in ('tests','insertion','semantics','strata'):
        print(k,str(data[k])[:2300])
