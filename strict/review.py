"""Matched Mercury trials. Compare both samples on identical Tycho years."""
from explore import read, sex, day, extra, collect, solve, P, evaluator, np, refine, geometry, save, dest, json

def revised():
    # Replace whole nights to avoid counting multiple reductions twice.
    for r in read('strict/mercury_review.csv'):
        fields = {'dec':('dec',),'eq':('ra','dec')}.get(r['frame'],(r['frame'],'dec'))
        for k,f in zip(('first','second'),fields):
            yield dict(body='Mercury',date=r['date'],day=day(r['date'])+sex(r['hour'])/24,
                       field=f,value=sex(r[k]),source=r['source'])

rows = list(revised())+list(extra())
seen = {r['date'] for r in rows}
raw = collect()
rows += [r for r in raw if r['body']=='Mercury' and r['date'] not in seen]
save('reviewed_input',sorted(rows,key=lambda r:r['day']))
late = [r for r in rows if r['date']>='1582']
early = [r for r in rows if r['date']<'1582']
sun = [r for r in raw if r['body']=='Earth']
earth = solve('Earth',sun,{},P)
solar = evaluator(sun,'Earth')
years = sorted({r['date'][:4] for r in late})
results,models = [],{}
for fold in (-1,0,1,2):
    test = [r for r in late if years.index(r['date'][:4])%3==fold]
    for label,addition in [('Tycho',[]),('combined',early)]:
        train = [r for r in late if r not in test]+addition
        seed = solve('Mercury',train,{'Earth':earth},P)
        score = evaluator(train,'Mercury')
        for extended in (False,True):
            q = refine(np.array(earth[:6]+seed+[0.]*4),solar,score,extended,True)
            x = q[:,None,None]
            models[f'{label}_{fold}_{extended}'] = q.tolist()
            results.append(dict(sample=label,fold=fold,extended=extended,days=len({r['date'] for r in train}),
                n=len(train),train_mae=score(x).mean(),held_n=len(test),held_years=' '.join(sorted({r['date'][:4] for r in test})),
                held_mae=evaluator(test,'Mercury')(x).mean() if test else '',
                early_mae=evaluator(early,'Mercury')(x).mean(),**geometry(q)))
    save('review',results)
    (dest/'review_models.json').write_text(json.dumps(models,indent=2))
