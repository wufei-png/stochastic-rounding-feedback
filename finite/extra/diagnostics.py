"""Sensitivity checks using sealed sources, historical totals and continuous drives."""
from pathlib import Path
import numpy as np
from scipy.signal import lfilter
from common import read,write,ci,put
from theory import L1,L2
from plan import jobs,FROZEN
from score import split,raw


def coefficient(tau,z):
    dt=tau/z.shape[1]
    s=dt*np.arange(1,z.shape[1]+1)
    def mode(l):
        return lfilter([l*np.exp(-l*dt/2)],[1.,-np.exp(-l*dt)],z,axis=1)
    g=abs(mode(L1)-mode(L2))*np.sqrt(dt/32)
    def pair(a,b):
        r=np.exp(-(a+b)*dt)
        return (a*b*dt/8)*lfilter([1.,r],[1.,-r],g,axis=1)
    V=pair(L1,L1)+pair(L2,L2)-2*pair(L1,L2)
    d=(L1*np.exp(-L1*(tau-s))+L2*np.exp(-L2*(tau-s)))/2
    wt=d*d
    wt[-1]*=.5
    return np.sqrt(2*V/np.pi)@wt*dt


def run(dest):
    control=[]
    fourth=[]
    for r in jobs():
        a=raw(r)
        z=split(a,r)['fresh']
        t=dict(id=r['id'],n=r['n'])
        for key,u,v in [('c23','raw23','D23'),('c4','raw4','D4'),('cXi','raw','Xi')]:
            y=z[u]-z[v]
            put(t,key,ci(y,10))
            t[key+'_z']=y.mean()/y.std(ddof=1)*np.sqrt(len(y)) if np.any(y) else 0.
            t[key+'_ratio']=z[u].std()/z[v].std()
        control.append(t)
    for i,tau in enumerate((.25,2.)):
        rng=np.random.default_rng(35103718+i)
        vals=[]
        for _ in range(128):
            z=rng.normal(size=(256,512))
            f=coefficient(tau,z)
            coarse=coefficient(tau,z.reshape(256,128,4).sum(2)/2)
            vals.append(np.stack([f,f-coarse]))
        coeff,diff=np.hstack(vals)
        for r in jobs():
            if r['tau']!=tau or r['eps']!=0:
                continue
            a=raw(r)
            x,o=a[:,3],a[:,11]
            m=r['m']
            row=dict(id=r['id'],m=m,tau=tau,seed=35103718+i,panels=512,npaths=len(coeff),
                     fourth=coeff.mean(),se=coeff.std(ddof=1)/np.sqrt(len(coeff)),mesh=diff.mean())
            put(row,'change',ci((x*x-o*o)*m**1.75))
            fourth.append(row)
    write(dest/'control.csv',control)
    write(dest/'variance.csv',fourth)
    weak=read(dest/'weak.csv')
    result=[]
    for m in (256,1024,4096,16384,65536):
        same=[r for r in weak if int(r['m'])==m]
        row=dict(m=m,cells=len(same),sign_ok=sum(float(r['repeat'])*float(r['measured_repeat'])>0 for r in same))
        for pred,truth in [('lead','observed'),('forecast','observed'),('block_forecast','block_observed'),
                           ('repeat','measured_repeat'),('jump','effect')]:
            err=[abs(float(r[pred])-float(r[truth])) for r in same if r[truth]]
            row[pred+'_mae']=np.mean(err) if err else ''
        result.append(row)
    write(dest/'legacy.csv',result)


if __name__=='__main__':
    run(Path('runs/finite-extra'))
