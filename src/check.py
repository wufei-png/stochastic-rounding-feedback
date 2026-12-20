"""Independent formulae, exact quadrature and deterministic kernel checks."""
import itertools
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from common import risk, regression
from design import example, spec


def kernel(cfg, draws, model):
    with tempfile.TemporaryDirectory(dir="build") as tmp:
        fp = Path(tmp)/"state"
        subprocess.run(["build/sim",fp],input=spec(cfg,draws,model),text=True,check=True)
        return np.fromfile(fp).reshape(-1,2,len(model[1]))


def direct(model, uniforms, period, step):
    M,a,x,g,_,_ = model
    M,a,x = [v.astype(np.longdouble) for v in (M,a,x)]
    y,m = x.copy(),x.copy()
    for i in range(len(uniforms)):
        u=uniforms[i-i%period]
        x=x-step*M@(g*np.ceil(x/g-u)-a)
        y=y-step*M@(y-a+g*np.ceil(m/g-u)-m)
        m=m-step*M@(m-a)
    return np.stack([x,y])


def compare(model,draws,R):
    N=len(draws)//R
    h=model[4]
    cfg=dict(n=1,N=N,R=R,key=0)
    result=kernel(cfg,draws,model)
    ref=[direct(model,draws[::R],1,h)]
    if R>1:
        ref.extend([direct(model,draws,R,h/R),direct(model,draws,1,h/R)])
    np.testing.assert_allclose(result,ref,atol=2e-12,rtol=0)
    return result


def exact():
    # Enumerate all relevant quarter-lattice thresholds. Two scalar substeps
    # starting at 1/2. X moves to 1/4 or 3/4. Y reads the reference 1/2.
    model=(np.eye(1),np.array([.5]),np.array([.5]),1.,1.,None)
    draws=[.125,.375,.625,.875]
    box=np.array([compare(model,np.array([[u],[v]]),2)[:,:,0]
                  for u,v in itertools.product(draws,repeat=2)])
    # Large step: common endpoint. Block: X always 1/2 with inner two
    # thresholds, 0 or 1 otherwise. Fresh: extremes each have mass 1/8.
    np.testing.assert_allclose(np.mean((box[:,:,0]-.5)**2,axis=0),[.25,.125,.0625])
    np.testing.assert_allclose(np.mean((box[:,:,1]-.5)**2,axis=0),[.25,.140625,.078125])
    np.testing.assert_allclose(np.mean((box[:,:,0]-box[:,:,1])**2,axis=0),[0,.078125,.046875])
    # Negative input, exact grid, tie and crossing many cells.
    model=(np.eye(3),np.array([4.,-2.,.25]),np.array([-.75,-1.,1.125]),.5,1.,None)
    u=np.array([[.5,.2,.25],[.7,.4,.25],[.5,.2,.3],[.1,.3,.9]])
    compare(model,u,2)
    for x,y in [(-1.125,.25),(-.25,-.375),(-1.125,-.125),(-.125,0.)]:
        grid=.5
        v=(np.arange(128)+.5)/128
        q=lambda w:grid*np.ceil(w/grid-v)
        de=q(x)-x-q(y)+y
        p=(abs(x-y)/grid)%1
        np.testing.assert_allclose([de.mean(),np.mean(de**2),abs(q(x)-q(y)).mean()],
                                   [0.,grid**2*p*(1-p),abs(x-y)])
    # Conditional independent export enumerated on all adjacent corners.
    M,a=example(4,.125)
    obj=M,M@a,.5*a@M@a
    for x in [np.array([-.4,2.7,.25,-1.]),np.array([.5,0.,0.,0.])]:
        f=x%1
        val=0.
        for bits in itertools.product([0,1],repeat=4):
            z=np.floor(x)+bits-a
            val+=.5*(z@M@z)*np.prod(np.where(bits,f,1-f))
        np.testing.assert_allclose(val,risk(x,obj,1),atol=2e-15)


def precision():
    gen=np.random.default_rng(47)
    for d in (1,3,4,5,6,10):
        A=gen.normal(size=(d,d))
        M=A.T@A/d+.1*np.eye(d)
        model=(M,gen.normal(size=d),gen.normal(size=d),.25,1/1024,None)
        compare(model,gen.uniform(size=(4096,d)),4)
    print("Independent ceiling recursion (long double), exact block laws and final export passed.")


if __name__=="__main__":
    exact()
    precision()
