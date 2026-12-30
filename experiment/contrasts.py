import csv
from pathlib import Path
from collections import Counter
from run import models,items,checks,arms,load,R

def read(name):
    with open(name+'.csv',encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def write(name,rows):
    with open(name+'.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
data=read('responses')
assert len(data)==len(set(r['job'] for r in data))<=96
pairs=read('pairs') if Path('pairs.csv').exists() else []
out=[]
for m in models:
    group=[p for p in pairs if p['model']==m]
    print(m,'follow-up',len(group))
    for a,b,target in [('C4','C3','initial'),('C2','C1','gold'),('C3','C2','initial'),('C4','C5','initial'),('C4','C6','initial')]:
        gain=[];loss=[];lo=hi=0
        for p in group:
            x,y=p[a],p[b]
            ref=p[target]
            if '?' not in [x,y]:
                if x==ref!=y:gain.append(p['item'])
                if y==ref!=x:loss.append(p['item'])
            lo+=int(x==ref)-int(y in [ref,'?'])
            hi+=int(x in [ref,'?'])-int(y==ref)
        n=len(group)
        out.append(dict(model=m,contrast=a+'-'+b,target=target,n=n,gain=' '.join(gain),loss=' '.join(loss),
                        lower_pp=round(100*lo/n,2) if n else 'NA',upper_pp=round(100*hi/n,2) if n else 'NA'))
    print('C2 correct -> C4',[(p['item'],p['C4']) for p in group if p['C2']==p['gold']])
    print('flagged',[(r['job'],r['status']) for r in data if r['model']==m and (r['status']!='stop' or r['order']!='1')])
write('contrasts',out)
for p in pairs:
    j=p['model']+'-'+p['item']+'-'
    initial=load(R/(j+'I.json'))['message']['content']
    requests=[load(R/(j+c+'.request')) for c in arms]
    a,b,c,d,e,f=requests
    assert all(z[1]['content']==initial for z in requests[:5])
    assert all(z[0]==a[0] for z in requests[:5])
    assert all(z[-1]['content'].endswith(b[-1]['content']) for z in (c,d,e,f))
    t=items[p['item']]
    assert t['proof'] not in str(a)
    for z in [c,d,e]:
        line=z[-1]['content'].splitlines()[0]
        assert all(line.count(label)==1 for label in t['labels'].values())
    assert t['labels'][p['initial']]+' (적합)' in d[-1]['content']
    assert len(f)==1 and f[0]['content'].endswith(d[-1]['content'])
print('verified contrasts and input matching')
