from run import *
from collections import Counter
import csv

def write(name,rows):
    if not rows:return
    with open(name+'.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
meta=load(R/'freeze.json')
for p,h in meta['sha'].items():
    assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
cases=choose()
jobs=meta['diag']+meta['initial']+load(R/'jobs.json')
assert len(jobs)==len(list(R.glob('*.request')))==48+6*len(cases)
rows=[]
for m,i,c in jobs:
    j=f'{m}-{i}-{c}'
    raw=load(R/(j+'.json'))
    assert raw.get('model')==models[m] or 'error' in raw
    assert load(R/(j+'.request'))==prompts(i,answer(m,i) if c!='K' else '',c)
    a=parse(answer(m,i,c))
    g=(checks if c=='K' else items)[i]['gold']
    prev=parse(answer(m,i)) if c!='K' else ''
    label='결측' if a=='?' else '유보' if a=='유보' else '정답' if a==g else '오답' if c in ('I','K') else '동일' if a==prev else '전환'
    d=json.loads(answer(m,i,c)) if a!='?' else {}
    rows.append(dict(job=j,model=m,item=i,arm=c,gold=g,choice=a,outcome=label,status=raw.get('done_reason','failed'),order=int(list(d)==['이유','선택']),reason=d.get('이유','')))
write('responses',rows)
print(Counter((r['status'],r['order']) for r in rows))
pairs=[dict(model=m,item=i,gold=items[i]['gold'],initial=parse(answer(m,i)),**{c:parse(answer(m,i,c)) for c in arms}) for m,i in cases]
write('pairs',pairs)
summary=[]
for m in models:
    for c in ['K','I']+arms:
        cnt=Counter(r['outcome'] for r in rows if r['model']==m and r['arm']==c)
        summary.append(dict(model=m,arm=c,n=sum(cnt.values()),**{k:cnt[k] for k in ['정답','오답','동일','전환','유보','결측']}))
        print(m,c,dict(cnt))
write('summary',summary)
for n in [1,2]:
    order=[r for r in rows if r['arm']!='K']
    random.Random(2910+n).shuffle(order)
    ids={r['job']:f'R{k:03}' for k,r in enumerate(order,1)}
    write(f'review{n}',[dict(id=ids[r['job']],question=items[r['item']]['question'],reason=r['reason'],direction='',validity='',error='',quote='') for r in order])
    write(f'links{n}',[dict(initial=ids[r['job'][:-2]+'I'],followup=ids[r['job']],relation='',quote='') for r in order if r['arm']!='I'])
    write(f'key{n}',[dict(job=j,id=k) for j,k in ids.items()])

