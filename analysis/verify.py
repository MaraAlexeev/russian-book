"""Recompute the main results from the published rows. No network or raw inputs needed."""
from study import *
d=json.loads((OUT/'nouns.json').read_text())
a=json.loads((OUT/'results.json').read_text())
assert len(d)==len({r['key'] for r in d})==10000
assert [r['rank'] for r in d]==list(range(1,10001))
assert all(u['ipm']>=v['ipm'] for u,v in zip(d,d[1:]))
assert Counter(r['status'] for r in d)==a['status']
assert len(SETS)-1==231
def audit(which):
    xs=[prepare(r) for r in d if 'track' in r and (which=='broader' or r['status']=='Core')]
    for f in range(5):
        trainrows=[x for x in xs if x.fold!=f]
        tr=train(trainrows)
        for x in xs:
            if x.fold==f:order(x,tr)
    if which=='core':
        assert labels.run(xs)==a['letters']
        for x in xs:
            info=diagnostics(x)
            assert all(x.r['test'][k]==v for k,v in info.items()),x.r['key']
            # Reconstruct the route with only the stress of each requested form exposed.
            import copy
            z=copy.copy(x);available=0
            for i in info['cues']:
                z.err={c:v&available for c,v in x.err.items()}
                assert route(z)[available.bit_count()]==i,x.w[0]
                available|=1<<i
            z.err={c:v&available for c,v in x.err.items()}
            assert route(z)==tuple(info['cues']) and choose(z,available)==info['model']
    result=evaluate(xs,which=='core')
    assert result['foldChoices']==a[which]['foldChoices']
    for key,summary in result['slices'].items():
        expected=a[which]['slices'][key]
        assert all(expected[k]==v for k,v in summary.items()),key
    return xs
core=audit('core');wide=audit('broader')
assert single_class(d)==a['head']
by={x.w[0]:x for x in core}
assert by['рука'].r['track'][8]=='рука́м' and by['зима'].r['track'][8]=='зи́мам'
assert by['земля'].r['test']['misses']==[7]
assert by['земля'].r['track'][7]=='земе́ль'
assert len(core)==8430 and len(wide)==9052
assert sum(not x.r['test']['misses'] for x in core)==8406
assert a['letters']['alternating']['correct']['byGroup']==282
print('Verified ranks, predictions, cue visibility, class tests, all fixed sets, folds and uncertainty checks.')


import oddballs
o=oddballs.run(d)
assert o==json.loads((OUT/'oddballs.json').read_text())
assert set(o['notes'])=={x.w[0] for x in core if x.r['test']['misses']}
assert o['special']==[15,53] and len(o['inserted'])==976
assert o['insertion']['aEnd']['True']['gpMiss']==6
assert o['tests']['vowel']['spoiled']==954
assert [(o['tests'][k]['exact'],o['tests'][k]['extra']) for k in
        ('original','plural','combined','extended')]==[(8406,0),(8413,0),(8419,6),(8426,44)]
assert o['tests']['extended']['givenOnly']==8409
assert set(o['tests']['extended']['bad'])=={'масло','мечта','дитя','кружево'}
assert [o['alternatives'][k]['exact'] for k in ('original','plural','extended')]==[610,616,617]
assert o['alternatives']['extended']['extra']==13
assert o['semantics']['All']['before']==400 and o['semantics']['All']['after']==405
assert len(o['meaning'])==92 and sum(v[1] for v in o['length'].values())==9040
assert o['strata']['genitive']['b']==22 and o['strata']['genitive / Animals']['b']==12
assert o['strata']['nominative']['c']==62
for x in core:
    # Replay follow-up with every unrequested accent erased.
    t=x.r['test']
    z=oddballs.setup(x,t['model'],t['cues'])
    allowed={0,*t['cues']}
    if oddballs.half(x.w):allowed.add(1)
    if oddballs.inserted(x.w) and x.group in ('A-end','Neuter-end'):allowed.add(7)
    assert set(z.known)==allowed
    before=z.mods
    z.t=tuple(v if i in allowed else None for i,v in enumerate(x.t))
    assert oddballs.setup(z,t['model'],t['cues']).mods==before
print('Verified follow-up scores, additional cue visibility and alternative tables.')
