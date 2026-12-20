"""Deterministic widths for fixed inputs. Reads no validation endpoints or scores."""
from collections import defaultdict
from fractions import Fraction as F
from math import sqrt
from pathlib import Path
import json
import numpy as np

from common import read,write
from regression import expected_variance


def small(n):
    # Rational scalar joint recursion. Thresholds for x and m=1/2 cut the unit interval.
    h=F(1,n)
    a=F(1,2)
    law={(a,a):F(1)}
    for _ in range(n):
        nxt=defaultdict(F)
        for (x,y),p in law.items():
            edges=sorted({0,a,x,1})
            assert 0<=x<=1
            for l,u in zip(edges,edges[1:]):
                q=(l+u)/2
                nxt[x-h*((x>q)-a),y-h*(y-a+((a>q)-a))]+=p*(u-l)
        law=nxt
    assert sum(law.values())==1
    return sum(p*(x-y)**2 for (x,y),p in law.items())


def scalar(n):
    h=1/n
    # At m=1/2, Y has variance h^2/4 times a geometric series.
    k=np.arange(n)
    v=h*h/4*(-np.expm1(2*k*np.log1p(-h)) if n>1 else k)/(2*h-h*h)
    d=expected_variance(np.zeros_like(v),v**.5,1.)
    lo=hi=est=0.
    r=(1-h)**2
    for j,q in enumerate(d.tolist()):
        a=h+sqrt(hi) if j else 0.
        lo=r*lo+h*h*max(q-a,0.)
        hi=r*hi+h*h*min(q+a,.25)
        est=r*est+h*h*q
    return np.sqrt([lo,est,hi])


def matrix(row,spec):
    M,a,x=(np.array(spec[k]) for k in ('M','a','x'))
    n,h,g=int(row['N']),float(row['h']),float(row['g'])
    A=np.eye(len(a))-h*M
    b=np.zeros_like(a)
    W=M.copy()
    V,L,G,H=np.zeros((4,len(a),len(a)))
    def step(B,d):
        return A@B@A.T+h*h*(M*d)@M
    for _ in range(n):
        d=expected_variance(np.zeros_like(a),np.sqrt(np.maximum(V.diagonal(),0)),g)
        delta=g*(b+np.sqrt(np.maximum(H.diagonal(),0)))
        L=step(L,np.maximum(0.,d-delta))
        H=step(H,np.minimum(g*g/4,d+delta))
        G=step(G,d)
        V=step(V,(x%g)*(g-x%g))
        x=x-h*M@(x-a)
        b=np.maximum(b,h*g*abs(W).max(1))
        W=A@W
    return np.sqrt(np.trace([L,G,H],axis1=1,axis2=2))


def detail(group,i,task,n,vals,exact=''):
    lo,p,hi=vals
    assert 0<=lo<=p+1.e-14 and p<=hi+1.e-14
    return dict(group=group,id=i,task=task,N=n,lo=lo,forecast=p,hi=hi,
                five=int(p>=.95*hi and p<=1.05*lo),exact_mse=exact)


if __name__=='__main__':
    rows=[]
    for k in range(21):
        n=2**k
        y=scalar(n)
        exact=''
        if n<=8:
            exact=small(n)
            assert y[0]<=sqrt(exact)<=y[-1]
        rows.append(detail('scalar',k,'half',n,y,exact))
    for ver,f in enumerate([Path('validation/frozen'),Path('validation/v2/frozen')],1):
        models=json.loads((f/'problems.json').read_text())
        for r in read(f/'predictions.csv'):
            y=matrix(r,models[r['task']])
            np.testing.assert_allclose(y[1],float(r['rms_y']),rtol=1.e-11,atol=1.e-14)
            rows.append(detail('v'+str(ver),r['id'],r['task'],r['N'],y))
    for group in ('scalar','v1','v2'):
        z=[r for r in rows if r['group']==group]
        print(group,len(z),sum(r['five'] for r in z))
    write('runs/validation/enclosure.csv',rows)
