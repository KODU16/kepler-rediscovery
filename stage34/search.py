"""Sparse implicit regression. The only inputs are anonymous arrays and budgets."""
from itertools import combinations, combinations_with_replacement, islice
import time
import numpy as np

def library(n, degree):
    return [p for d in range(degree+1) for p in combinations_with_replacement(range(n),d)]

def design(x, terms):
    return np.column_stack([np.prod(x[:,p],axis=1) for p in terms])

def fit(x, cfg, rng, destination):
    # Compare homogeneous relations after unit-norm scaling. Penalize vanishing terms.
    start=time.perf_counter()
    terms=library(x.shape[1],cfg['degree'])
    rng.shuffle(terms)
    matrix=design(x,terms)
    norms=np.linalg.norm(matrix,axis=0)
    if np.any(norms==0):
        raise ValueError("zero feature")
    R=np.linalg.qr(matrix/norms,mode='r')
    trace=[]
    front=[]
    count=0
    best=float('inf')
    # Require all raw variables and at least two observations per free coefficient.
    for k in range(2,min(cfg['max_terms'],len(x)//2+1)+1):
        candidates=(p for p in combinations(range(len(terms)),k)
                    if len(set().union(*(terms[j] for j in p)))==x.shape[1])
        best_size=float('inf')
        while batch:=list(islice(candidates,cfg['batch'])):
            idx=np.asarray(batch)
            A=R.T[idx].transpose(0,2,1)
            _,s,v=np.linalg.svd(A,full_matrices=False)
            c=v[:,-1,:]
            loss=s[:,-1]/np.maximum(np.min(abs(c),axis=1),1e-15)
            cost=np.array([sum(max(1,2*len(terms[j])-1) for j in p)+k-1 for p in batch])
            score=loss+cfg['penalty']*cost
            # Store every support, fitted coefficient vector and training score.
            np.savez(destination/f'{count:07}.npz',terms=idx,coef=c/norms[idx],loss=loss,cost=cost)
            j=int(np.argmin(score))
            if score[j]<best_size:
                best_size=float(score[j])
                raw=c[j]/norms[idx[j]]
                rec=dict(terms=[terms[i] for i in batch[j]],coef=(raw/raw[np.argmax(abs(raw))]).tolist(),
                         loss=float(loss[j]),cost=int(cost[j]),score=best_size,at=count+j+1,
                         seconds=time.perf_counter()-start)
                trace.append(rec)
                if best_size<best:
                    best=best_size
                    winner=rec
            count+=len(batch)
        if best_size<float('inf'):
            front.append(rec)
    return dict(library=terms,count=count,winner=winner,by_size=front,trace=trace,
                elapsed=time.perf_counter()-start)
