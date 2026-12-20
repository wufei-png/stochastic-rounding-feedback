"""Exploratory extension of the finite-jump diagnostic on the old weak-link grid."""
from pathlib import Path
import numpy as np
from scipy.signal import lfilter
from theory import L1,L2,RHO,k,ell
from common import read,write
from coefficient import evaluate
from plan import FROZEN


def states(z,u):
    dt=1/z.shape[1]
    def mode(noise,l):
        r=np.exp(-dt*l)
        y=lfilter([np.exp(-dt*l/2)],[1.,-r],noise,axis=1)
        # (1-l t) exp(-l t) at midpoint lags
        derivative=(1+.5*l*dt)*y-l*dt*lfilter([1.],[1.,-r],y,axis=1)
        return l*y,derivative
    high,dh=mode(z,L1)
    low,dl=mode(z,L2)
    g=-(high-low)*np.sqrt(dt/32)
    direct=-.125*np.sqrt(dt)*(dh+dl+(high-low)/RHO)
    mag=abs(g)
    mag[:,1:]+=abs(g[:,:-1])
    noise=u*np.sqrt(mag)
    h=-(mode(noise,L1)[0]-mode(noise,L2)[0])*np.sqrt(dt/8)
    return direct,h


def projected(z,u,old):
    a,b=states(z,u)
    n=z.shape[1]
    lag=1-np.arange(1,n+1)/n
    d=.5*(L1*np.exp(-L1*lag)+L2*np.exp(-L2*lag))
    weight=np.ones(n)/n
    weight[-1]*=.5
    out=[]
    for c in sorted({float(r['c']) for r in old}):
        x=b+c*a
        y=np.sign(x)*x[:,-1:]
        for r in old:
            if float(r['c'])!=c:
                continue
            delta=int(r['m'])**(-.25)
            jump=d*delta
            v=(abs(x)*np.maximum(jump-y,0)*(y>0))@weight/delta**2
            diff=abs(y-jump*.5)-abs(y-jump)
            t=(np.minimum(abs(x),delta*.5)*diff)@weight/(2*delta**2)
            out.append((v,t))
    return np.array(out)


def run():
    seed=509234012
    rng=np.random.default_rng(seed)
    old=sorted([r for r in read(FROZEN/'history.csv') if r['arm']=='large'],key=lambda r:float(r['c']))
    block={(r['m'],r['c']):r for r in read(FROZEN/'history.csv') if r['arm']=='reuse'}
    switch={(r['m'],r['c']):float(r['D4']) for r in read(FROZEN/'switch.csv')}
    z=np.eye(1,512)
    np.testing.assert_allclose(states(z,z*0)[0][0],-.5*ell((np.arange(512)+.5)/512)/np.sqrt(512),atol=1e-14)
    rows=[]
    for j in range(128):
        z,u=rng.standard_normal((2,256,512))
        f=projected(z,u,old)
        low=projected(*[v.reshape(256,128,4).sum(2)/2 for v in (z,u)],old)
        rows.append(np.stack([f,f-low],axis=1))
    stats=np.concatenate(rows,axis=-1)
    dest=[]
    for r,q in zip(old,stats,strict=True):
        key=r['m'],r['c']
        shift=block[key]
        w=dict(m=key[0],c=key[1],eps=float(r['eps']),n=32768,seed=seed)
        for label,(v,diff) in zip(['jump','repeat'],q.transpose(1,0,2)):
            w.update({label:v.mean(),label+'_se':v.std(ddof=1)/np.sqrt(v.size),label+'_mesh':diff.mean()})
        b=evaluate(1,w['eps']).sum(-1)
        lead=float(r['lead'])
        w.update(effect=switch.get(key,''),measured_repeat=float(shift['D4']),lead=lead,observed=float(r['Xi']),
                 forecast=lead+w['jump']+b[:2,0].mean(),fixed=b[:,0].sum()*.5 if w['eps'] else '',
                 block_observed=float(r['Xi'])+float(shift['Xi']),
                 block_forecast=lead+w['jump']+w['repeat']+b[:2,0].mean()+b[:2,2].mean())
        dest.append(w)
    write(Path('runs/finite-extra/weak.csv'),dest)


if __name__=='__main__':
    run()
