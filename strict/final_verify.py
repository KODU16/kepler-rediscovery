"""Replay the chosen full and held-out orbits; export observations, coordinates and checks."""
from final_fit import Model, names, split, np, json, dest, save, raw, cases
from six import position
from explore import read, plane

chosen = json.loads((dest/'final_model.json').read_text())
label = chosen['case']
candidates = json.loads((dest/'final_candidates.json').read_text())
series,errors,checks = [],[],[]
for fold in (-1,0,1,2):
    params = {b:np.array(p) for b,p in candidates[f'{label}_{fold}'].items()}
    train,test = split(fold)
    fit = Model(train,params,label)
    q = {b:v[:,None,None] for b,v in params.items()}
    # Check that perturbing a period affects the same objective in block and global evaluations.
    for b in names:
        tmp = {k:v.copy() for k,v in q.items()}
        tmp[b][12] *= 1.00001
        block = float((fit.score(tmp,b)-fit.score(q,b))[0])
        global_change = float((fit.score(tmp,'Earth')-fit.score(q,'Earth'))[0])
        assert abs(block-global_change)<1e-6 and abs(block)>1e-9
        checks.append(dict(fold=fold,body=b,block_change=block,total_change=global_change))
        if fold==-1:
            p = params[b]
            t = np.arange(720)*p[12]/720
            x,y = plane(p[:12],np.arange(720)*.5)
            X,Y,Z = position(q[b],b,t)[:,0,:]
            assert np.allclose(x*x+y*y,X*X+Y*Y+Z*Z)
            series.extend(dict(body=b,index=i,day=float(t[i]),x=x[i],y=y[i],X=X[i],Y=Y[i],Z=Z[i]) for i in range(720))
    current = Model(test,params,label,True) if test else fit
    for b in names:
        e = current.angles(q,b)[0]
        for r,v in zip(current.direct[b],e,strict=True):
            errors.append(dict(fold=fold,date=r['date'],body=b,field=r['field'],source=r['source'],absolute_arcmin=v))
    v = current.links['Earth'](q)[0]
    for edge,err in zip(current.edges[:current.npair],v[:current.npair],strict=True):
        a,b,kind,t,target,src,d = edge
        errors.append(dict(fold=fold,date=d,body=a,field='Sun' if b=='Earth' else b,source=src,absolute_arcmin=err))
    if fold==-1:
        events = [dict(body=e[0],other=e[1],kind=e[2],source=e[5],text=e[6],candidate_days=len(e[3]),
                       excess_deg=z/(60*fit.weight)) for e,z in zip(fit.edges[fit.npair:],v[fit.npair:],strict=True)]
        save('final_events',events)
for full in [True,False]:
    err=[r['absolute_arcmin'] for r in errors if (r['fold']==-1)==full]
    reference = next(r for r in chosen['ranking'] if r['case']==label)
    assert len(err)==(623 if full else 615)
    assert abs(np.mean(err)-reference['direct_mae' if full else 'pooled'])<1e-8
    print(full,len(err),np.mean(err))
save('final_replay',errors)
save('final_tracks',series)
save('final_feedback',checks)
