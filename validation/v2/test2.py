import second
import tempfile,subprocess,math
from pathlib import Path
import numpy as np
from audit import stream
from check import direct
from design7 import config,problem,jobs

def exact(r,row):
    M,a,x,C=problem(r['task'])
    d=len(a)
    h,R,N,g=[r[k] for k in ('h','R','N','g')]
    u=stream(r['key'],R*N,d)
    obj=(M,a,x,g,h,None)
    ref=np.array([direct(obj,u[::R],1,h),direct(obj,u,R,h/R),direct(obj,u,1,h/R)])
    state=np.max(abs(row[:-3]-ref.ravel()))
    lam,Q=np.linalg.eigh(M)
    def cv(t,draws):
        n=len(draws)
        P=(Q*(1-lam*t)**np.arange(n,-1,-1)[:,None,None])@Q.T
        W=P[1:]@M
        m=a+(P[::-1]@(x-a))
        frac=(m[:-1]/g)%1
        variance=np.cumsum(((t*g*W)**2@(frac*(1-frac))[:,:,None])[:, :,0][::-1],axis=0)[::-1]
        B=np.round(m[-1]/g)*g
        grad=C@(m[-1]-a)+C.diagonal()*(B-m[-1])
        z=w=x.copy()
        b=v=0.
        for k,U in enumerate(draws):
            def adjust(z,e):
                var=variance[k]
                arg=(m[-1]-B+P[k]@(z-m[k]))/np.sqrt(2*np.maximum(1e-30,var))
                erf=np.array([math.erf(round(q*512)/512) if vv>1e-30 else 0 for q,vv in zip(arg,var)])
                return -t*(grad+g*C.diagonal()*erf/2)@(W[k]@e)
            ex=g*np.ceil(z/g-U)-z
            ey=g*np.ceil(m[k]/g-U)-m[k]
            v+=adjust(z,ex)-adjust(w,ey)
            y=abs(z-m[k])%g
            b+=t*t*np.sum(W[k]**2,axis=0)@(y*(g-y))
            z=z-t*M@(z-a+ex)
            w=w-t*M@(w-a+ey)
        return v,b
    cl,br=cv(h,u[::R]);cf,_=cv(h/R,u)
    deltas=abs(row[-3:]-[cl,cf,br])
    err=dict(id=r['id'],state=float(state),large=deltas[0],fine=deltas[1],bracket=deltas[2])
    if state>1e-10 or deltas.max()>1e-9:raise ValueError(err)
    return err

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'test'
        for j in [1,9,21]:
            r=dict(jobs()[j],key=992020+30*j,n=3,N=57,h=1/64)
            subprocess.run(['build/v7-chains2',p],input=config(r),check=True)
            print(exact(r,np.fromfile(p).reshape(3,-1)[0]))
