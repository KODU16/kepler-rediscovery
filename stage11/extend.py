"""Add Maragha reductions with a separate epoch correction, using matching holdout dates."""
from joint import root,out,load,fit,pd
from concurrent.futures import ProcessPoolExecutor

def run(label):
    train,test,a,_=load()
    m=pd.read_csv(root/'stage11/maragha.csv')
    # Anchor historical Julian dates at 1582 Jan 1 Julian midnight.
    m['day']=m.jdn-2298884+(m.date=='1266-12-19').astype(float)+(m.date=='1270-10-15')*2.5/24
    m['body']='Mars'
    m['observer']='M'
    m['weight']=.09
    m['value']=m.dms.map(lambda x:float(x.split(':')[0])+float(x.split(':')[1])/60)
    m['observation_id']=['M'+str(i) for i in m.index]
    if label=='maragha_full':
        train=pd.concat([train,test])
        test=test.iloc[:0]
    else:
        a=a[a.use!='same_day_excluded']
    return fit(pd.concat([train,a,m],ignore_index=True),test,2,label)

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        r=pd.DataFrame(pool.map(run,['maragha','maragha_full']))
    r.to_csv(out/'maragha_summary.csv',index=False)
    print(r.to_string(index=False))
