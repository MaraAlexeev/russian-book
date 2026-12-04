"""Prepare the ranked sample and compact source extracts. Run from project root."""
import csv,zipfile,gzip,json,re,hashlib,unicodedata
from collections import defaultdict,Counter
from pathlib import Path
C=Path('.cache/stress')
OUT=Path('output/noun-stress')
V='аеёиоуыэюя'
A='\u0301'
def plain(w):return w.lower().replace(A,'').replace('\u0300','').replace('ё','е')
def rank():
    z=zipfile.ZipFile(C/'Freq2011.zip')
    rows=csv.DictReader(z.read('freqrnc2011.csv').decode('utf-8-sig').splitlines(),delimiter='\t')
    counts=defaultdict(float)
    for r in rows:
        if r['PoS']=='s':counts[plain(r['Lemma'])]+=float(r['Freq(ipm)'])
    return sorted(counts.items(),key=lambda x:(-x[1],x[0]))[:10000]
def getz(keep):
    z=zipfile.ZipFile(C/'zal.zip'); result=defaultdict(list)
    for n in z.namelist():
        if '/Нарицательные/' not in n:continue
        for line in z.read(n).decode('utf-8-sig').splitlines():
            if not line.strip():continue
            head=line.split()[0].split('/')[-1].strip('*')
            k=plain(head)
            if k in keep:result[k].append(line)
    return result
def getw(keep):
    result=defaultdict(list)
    with gzip.open(C/'ru.gz','rt') as f:
        for l in f:
            if '"noun"' not in l:continue
            d=json.loads(l);k=plain(d['word'])
            if d['pos']!='noun' or k not in keep:continue
            forms=d.get('forms',[])
            decl=[[x['form'],x.get('tags',[])] for x in forms if x.get('source')=='declension']
            canon=[[x['form'],x.get('tags',[])] for x in forms if 'canonical' in x.get('tags',[])]
            if not decl and not canon:continue
            senses=[x.get('glosses',[''])[0] for x in d.get('senses',[]) if x.get('glosses') and 'form-of' not in x.get('tags',[])]
            if not senses and not decl:continue
            result[k].append(dict(w=d['word'],c=canon,d=decl,g=senses[:4]))
    return result
if __name__=='__main__':
    keys=dict(rank());print(len(keys))
    for name,fn in [('z',getz),('w',getw)]:
        d=fn(keys);print(name,len(d))
        (C/(name+'.json')).write_text(json.dumps(d,ensure_ascii=False))
