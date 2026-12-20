import second
"""Post-lock diagnosis, exact sampled first moments and plug-in terminal Gaussian distributions."""
import numpy as np
from design7 import base,problem,jobs,write,links,frozen
from common import read,risk
from regression import expected_variance

def diagnostic(r):
    M,a,x,C=problem(r['task'])
    d=len(a);g=r['g']
    z=np.fromfile(base/'raw'/('%02d.f64'%r['id'])).reshape(r['n'],6*d+3)
    u=z[:,:-3].reshape(len(z),6,d)
    obj=C,C@a,0.
    averages=u.mean(0)
    cov=np.stack([np.cov(s,rowvar=False,ddof=0) for s in u.swapaxes(0,1)])
    def normal(m,V):
        return risk(m,obj,g,False)+.5*np.sum(C*V)+.5*expected_variance(m,np.sqrt(np.maximum(V.diagonal(),0)),g)@C.diagonal()
    rows=[]
    for j,tag in enumerate('LPF'):
        i=2*j
        m,V=averages[i+1],cov[i+1]
        b=averages[i]-m
        yy=normal(m,V)
        xx=normal(m+b,cov[i])
        shift=normal(m+b,V)-yy
        linear=b@(C@(m-a)+C.diagonal()*(.5*g-m%g))
        obs=(risk(u[:,i],obj,g)-risk(u[:,i+1],obj,g)).mean()
        rows.append(dict(id=r['id'],tag=tag,raw=obs,mean_only=shift,linear=linear,
                         variance=xx-yy-shift,shape=obs-xx+yy,gauss=xx-yy,near=min(abs((m/g+.5)%1-.5)*g/np.sqrt(V.diagonal()))))
    return rows

if __name__=='__main__':
    rows=[v for r in jobs() if r['task'] not in links for v in diagnostic(r)]
    write(base/'diagnosis.csv',rows)
    for v in rows:
        if v['id']%3==1:
            print(v['id'],v['tag'],*(round(v[k]*1e6) for k in ['raw','mean_only','linear','variance','shape','gauss']),round(v['near'],2))
