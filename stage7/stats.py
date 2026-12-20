"""Summarize all trials including failed optimizations in denominators."""
from trials import cfg,np,json,out,write
from collections import defaultdict
from scipy.stats import binomtest
groups=defaultdict(list)
trials=[]
for seed in range(cfg['start'],cfg['start']+cfg['seeds']):
    for r in json.loads((out/'runs'/f'{seed}.json').read_text()):
        model=r.pop('model',{})
        for key in ('shape','area'):
            if model:
                r[key+'_winner']=json.dumps(model[key]['terms'])
        groups[r['method'],r['sigma']].append(r)
        trials.append(r)
write('trials',trials)
rows=[]
for (name,s),rs in groups.items():
    n=len(rs)
    count=sum(r['joint'] for r in rs)
    if n!=(1 if s==0 else cfg['seeds']):
        raise ValueError((name,s,n))
    entry=dict(method=name,sigma=s,n=n,failed=sum('failure' in r for r in rs),joint=count,rate=count/n)
    if n>1:
        ci=binomtest(count,n).proportion_ci(method='wilson')
        entry.update(low=ci.low,high=ci.high)
    for k in ['area_ok','shape_ok','angle_ok']:
        entry[k]=sum(r[k] for r in rs)
    for k in ['n_train','n_test','mars_arcmin','mars_days','focus','area_rel']:
        a=[r[k] for r in rs if k in r]
        if a:
            entry[k]=np.median(a)
    if name!='main':
        ref=groups['main',s]
        pairs=[(a['joint'],b['joint']) for a,b in zip(rs,ref,strict=True) if a['seed']==b['seed']]
        if len(pairs)!=n: raise ValueError('unpaired')
        gain=sum(a and not b for a,b in pairs)
        loss=sum(b and not a for a,b in pairs)
        entry.update(gains=gain,losses=loss)
    rows.append(entry)
    print(name,s,count,entry['failed'],entry['angle_ok'],entry['shape_ok'],entry['area_ok'],round(entry.get('mars_arcmin',-1),2))
write('rates',rows)
print(len(trials))
