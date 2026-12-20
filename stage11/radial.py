"""Targeted radial and time information; one fit, no ellipse or area penalties."""
import targeted as t
from targeted import w,np,pd,json,root,sex,day,basis,rot,ray,unit,angular,save
from diagnose_targeted import check

src=root/'stage11'
prior=t.out
t.out=root/'results/stage15'
t.out.mkdir(exist_ok=True)
r=pd.read_csv(src/'radial.csv')
sun=pd.read_csv(src/'projection.csv')
for df in [r,sun]:
    for vol,g in df.groupby('volume'):
        # Public edition uses cached page numbers instead of the full reference works.
        pages=pd.read_csv(root/'stage11/page_lookup.csv').drop_duplicates(['volume','line'])
        lookup=pages[pages.volume==vol].set_index('line').translation_page
        df.loc[g.index,'translation_page']=g.line.map(lookup)
r['use']=np.where(r.kind=='Padua_check','check','train')
save(r,'sources')
sun['use']=sun.classification!='unreliable_check'
sun['net_width']=sun.width-10
sun['sigma']=np.where(sun.classification=='haze',.50,.28)
save(sun,'projections')

def observations():
    d=t.prepare()
    w.refs['GemFoot']=ray(np.array([[93+33/60+20/3600,16+40.5/60]]))[0]
    rows=[]
    keep=np.ones(len(d),bool)
    for j,v in r[r.use=='train'].iterrows():
        same=(d.date==v.date)&(d.body==v.body)
        # Substitute instead of counting the declination or converted RA twice.
        if v.field1 in ('ra','lon') or v.field1=='Mars':
            keep[same]=False
        for k in ['1','2']:
            f=v['field'+k]
            if pd.isna(f):continue
            rows.append(dict(date=v.date,day=day(v.date)+sex(v.hour)/24,body=v.body,
                field=f,value=sex(v['dms'+k]),observer='arc',ref=f'{v.volume}:{v.line}',
                observation_id=f's15_{j}_{k}',weight=.25 if v.kind in
                ('low_altitude','clock_approx','reduced_check_year') else 1))
    save(d[~keep],'superseded')
    return pd.concat([d[keep],pd.DataFrame(rows)],ignore_index=True)

def projection_loss(A,P,report=False):
    # Small-angle projection of a fixed apparent disk scale through the same aperture.
    sel=sun.use.to_numpy()
    E=basis(sun.date.map(day).to_numpy()+.5,P,2)@A
    factor=1/np.linalg.norm(E,axis=1)
    x=factor/sun.sigma.to_numpy()
    y=sun.net_width.to_numpy()/sun.sigma.to_numpy()
    scale=(x[sel]@y[sel])/(x[sel]@x[sel])
    if report:
        save(sun.assign(estimated=10+scale*factor,relative_distance=1/factor),'projections')
    return (scale*x-y)[sel]

def annotate_geometry(folder, comparison):
    # 两种曲线用同一条轨迹。直接读取本次结果，避免重跑时沿用旧数值。
    path=folder/'fit.json'
    model=json.loads(path.read_text(encoding='utf-8'))
    stats=model['stats']
    if 'focus_au' not in stats['geometry'] or 'focus_au' not in comparison:
        return
    note=(f"同一条火星轨迹采用两种曲线拟合。符号回归选出的稀疏方程（stats.shape）给出焦点偏差 "
          f"{stats['geometry']['focus_au']:.4f}（stats.geometry.focus_au）。论文用一般二次曲线比较各阶段，"
          f"所得偏差为 {comparison['focus_au']:.4f}（compare.csv 的 stage15 行，focus_scaled），"
          f"占该曲线半长轴的 {comparison['focus_au']/comparison['a']:.2%}。两处均以地球参考轨道半径为单位。")
    stats.pop('geometry_note',None)
    model['stats']={}
    for key,value in stats.items():
        model['stats'][key]=value
        if key=='geometry':
            model['stats']['geometry_note']=note
    path.write_text(json.dumps(model,indent=2,ensure_ascii=False),encoding='utf-8')

def diagnose():
    rows=[]
    opp=t.csv('oppositions')
    v=r[r.use=='check'].iloc[0]
    for folder in [prior,t.out]:
        a,err=check(folder)
        opp[folder.name]=err
        model=json.loads((folder/'fit.json').read_text(encoding='utf-8'))
        C=model['coeff'];P=model['periods']
        d=np.array([day(v.date)+sex(v.hour)/24])
        E=basis(d,P['Earth'],2)@C['Earth']
        M=basis(d,P['Mars'],4)@C['Mars']
        a['padua_arcmin']=angular(unit(M-np.c_[E,np.zeros(1)]),ray(np.array([[sex(v.dms1),sex(v.dms2)]])))[0]*60
        use=(opp.date_label!='1591-06-08')&(opp.date_label!='1600-01-19')
        a.update(median8=np.median(err[use]),rms8=np.sqrt(np.mean(err[use]**2)))
        rows.append(a)
    save(opp,'oppositions')
    stats=pd.DataFrame(rows).rename(columns={'focus_au':'focus_scaled','radial_rmse_au':'radial_scaled'})
    save(stats,'compare')
    annotate_geometry(t.out,rows[-1])
    print(stats.to_string(index=False))

if __name__=='__main__':
    w.solar_size_loss=projection_loss
    t.reconstruct_once(observations())
    result=json.loads((t.out/'fit.json').read_text(encoding='utf-8'))
    projection_loss(result['coeff']['Earth'],result['periods']['Earth'],True)
    diagnose()
