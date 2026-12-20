from pathlib import Path
import tempfile
import subprocess
import numpy as np
from numpy.polynomial.legendre import leggauss
from common import write, put, ci
from theory import k
from plan import jobs,config
from score import raw
from coefficient import evaluate


def variance(tau):
    z,w=leggauss(80)
    s=(z+1)*tau/2
    r=1/np.sqrt(8)
    l=np.array([1+r,1-r])
    c=l*[r,-r]
    rate=l[:,None]+l
    V=(-np.expm1(-s[:,None,None]*rate)/rate*np.outer(c,c)).sum((1,2))/4
    profile=np.array([evaluate(t,order=48)[0,0,1] for t in s])
    wt=tau*w*k(tau-s)**2
    return wt@np.sqrt(V*2/np.pi), wt@profile, wt@V


def replay(r):
    dest=Path('runs/finite-extra')
    dest.mkdir(exist_ok=True,parents=True)
    orig=raw(r)
    with tempfile.TemporaryDirectory(dir=dest) as td:
        path=Path(td)/'data'
        subprocess.run(['build/transmission',path],input=config(r),text=True,check=True)
        a=np.fromfile(path,dtype='<f8').reshape(r['n'],29)
    np.testing.assert_array_equal(orig[:,8:12],a[:,:4])
    np.testing.assert_array_equal(orig[:,20:24],a[:,4:8])
    np.testing.assert_array_equal(orig[:,:4],a[:,20:24])
    assert a[:,[13,28]].max()==0.
    m=r['m']
    x,b=a[:,3]*m,a[:,7]*m
    np.testing.assert_allclose(b-x,a[:,17:20].sum(1),atol=5.e-12,rtol=1.e-11)
    slope=np.divide(abs(b)-abs(x),b-x,out=np.sign(x),where=b!=x)*.5
    var,linear,quad=variance(r['tau'])
    row=dict(id=r['id'],tau=r['tau'],m=m,V0=var*np.sqrt(m),linear_prediction=linear,
             quad_prediction=quad,predicted=linear-quad)
    bracket=a[:,10]+a[:,11]-a[:,12]
    base,own,curvature,backflow=a[:,24:28].T*m**(-.25)
    difference=(a[:,23]**2-a[:,3]**2)*m**1.75
    total=base+own-curvature+backflow
    for name,data in dict(off_input=base,recurrence=own,negative_square=-curvature,backflow=backflow,
                    full_change=total,check=total-difference,transmissions=a[:,8],codes=a[:,9],none=(a[:,8]==0)*1.,
                    block_transmissions=a[:,14],different=a[:,15],lost=a[:,16],
                    ref=a[:,10],linear=a[:,11],quad=a[:,12],net=a[:,11]-a[:,12],
                    bracket=bracket,innovation=x*x-bracket,absolute_change=.5*(abs(b)-abs(x)),
                    integrator=slope*a[:,17],state=slope*a[:,18],reread=slope*a[:,19]).items():
        put(row,name,ci(data))
    return row


if __name__=='__main__':
    rows=[]
    for r in jobs():
        if not r['eps']:
            print(r['id'],flush=True)
            rows.append(replay(r))
    write('runs/finite-extra/transmission.csv',rows)
