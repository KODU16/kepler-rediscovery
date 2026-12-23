"""Check feedback for every planet and compare a longer full-data search."""
from six import Joint, np, names, geometry, save, dest, json
rows,models = [],{}
for mode in ['mars','full','weak']:
    j = Joint(-1,mode)
    before,after = j.run(limit=48)
    models[mode] = {b:p.tolist() for b,p in j.q.items()}
    q = {b:p[:,None,None] for b,p in j.q.items()}
    v = j.links['Earth'](q)[0]
    mask = np.array([e[2]!='measured' for e in j.edges])
    for b in names:
        # A phase change must affect coupled events; its block cost must match the global change.
        tmp = dict(q)
        tmp[b] = q[b].copy()
        tmp[b][1] += .1
        delta = j.score(tmp,'Earth')-j.score(q,'Earth')
        block = j.score(tmp,b)-j.score(q,b)
        assert np.allclose(delta,block,atol=1e-7,rtol=0)
        change = abs(j.links['Earth'](tmp)[0]-v)
        assert change[mask].sum()>0
        x = np.r_[j.q['Earth'][:6],j.q[b]]
        rows.append(dict(mode=mode,body=b,before=before,after=after,moves=j.moves[b],
                         direct_mae=j.single[b](x[:,None,None]).mean(),events_affected=sum(change[mask]>1e-8),
                         satisfied=sum(v[mask]==0),**geometry(x)))
    print(mode,after,rows[-5]['focus_pct'],rows[-5]['satisfied'],flush=True)
    save('six_long',rows)
    (dest/'six_long_models.json').write_text(json.dumps(models,indent=2))
