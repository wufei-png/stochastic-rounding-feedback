"""Long-precision replay for the intervention and its fourth-coordinate control."""
from pathlib import Path
from math import erf
import numpy as np
from design import parameters,schedule
from audit import stream
from common import write


def replay(job):
    N=job['N']
    M,a,_,_,h,_=parameters(job)
    ld=np.longdouble
    M,a=M.astype(ld),a.astype(ld)
    seq=stream(job['key'],2*N,4)[::2]
    # Independently diagonalize to recover the terminal propagation kernels.
    lam,U=np.linalg.eigh(np.asarray(M,float))
    powers=(1-h*lam)**np.arange(N-1,-1,-1)[:,None]
    W=(U[3]*powers*lam)@U.T
    P=(U[3]*powers*(1-h*lam))@U.T
    v=np.cumsum(W[::-1,0]**2)[::-1]*.25*h*h
    if job['c']==0:
        v*=0
    x,y=a.copy(),a.copy()
    control=0.
    for i,u in enumerate(seq):
        q=np.ceil(x-u)
        q[-1]=x[-1]
        e=np.ceil(a-u)-a
        if v[i]>1.e-36:
            def score(z):
                t=(P[i]@(z-a))/np.sqrt(2*v[i])
                return erf(round(float(t)*512)/512)
            control-=h*(score(x)*(W[i]@(q-x))-score(y)*(W[i]@e))
        x-=h*(M@(q-a))
        y-=h*(M@(y-a+e))
    actual=np.fromfile(Path('runs/channel')/('channel-%02d.f64'%job['id']),dtype='<f8',count=9)
    err=abs(np.r_[x,y,control]-actual)
    if err.max()>1.e-10:
        raise ArithmeticError((job['id'],err))
    return dict(N=N,c=job['c'],endpoint_error=float(err[:8].max()),control_error=float(err[8]))


if __name__=='__main__':
    write('runs/channel/check.csv',[replay(r) for r in schedule()
                                    if r['task']=='family' and r['N'] in (4096,65536)])
