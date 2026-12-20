"""Independent local checks. Use only tiny, unrelated toys before the lock."""
import itertools
import tempfile
import subprocess
from pathlib import Path
import numpy as np
from scipy.special import erf
from audit import stream
from design import example
from plan import config
from coefficient import evaluate,direct
from mixture import conditional


def replay(job,record):
    M,a=example(4,job['eps'])
    N,h=job['N'],job['h']
    U=stream(job['key'],N,4)
    lam,Q=np.linalg.eigh(M)
    z=(1-h*lam)**np.arange(N-1,-1,-1)[:,None]
    P=(Q[None,1:,:]*(z*(1-h*lam))[:,None,:])@Q.T
    W=(Q[None,1:,:]*(z*lam)[:,None,:])@Q.T
    if not job['eps']:
        W[:,2,0]=0
    v=np.cumsum(W[::-1,:,0]**2,axis=0)[::-1]*(h/2)**2
    inv=1/np.sqrt(2*np.where(v>1e-36,v,np.inf))
    ld=np.longdouble
    M,a=M.astype(ld),a.astype(ld)
    x=np.tile(a,(6,1))
    cv=np.zeros((3,3),dtype=ld)
    counts=np.zeros(6)
    def draw(z,u):
        q=np.ceil(z-u)
        q[1]=z[1]+np.ceil(a-u)-a
        q[2,-1]=z[2,-1]
        return q
    for i,u in enumerate(U):
        q=draw(x[:3],u)
        score=erf(np.round(np.array(((x[:3]-a)@P[i].T)*inv[i],float)*512)/512)
        cv-=h*score*((q-x[:3])@W[i].T)
        counts[:3]+=[q[0,3]!=0,abs(x[0,3])<=h/2,abs(x[3,3])<=h/2]
        x[:3]-=h*((q-a)@M)
        r=draw(x[3:],u)
        x[3:]-=h/2*((r-a)@M)
        s=draw(x[3:],u)
        x[3:]-=h/2*((s-a)@M)
        counts[3:]+=[r[0,3]!=0,s[0,3]!=0,r[0,3]!=0 and r[0,3]==s[0,3]]
    reference=np.r_[x.ravel(),cv[0]-cv[1],cv[2]-cv[1],counts]
    err=abs(reference-record)
    assert err.max()<1.e-10, (err.max(),np.argmax(err))
    return dict(id=job['id'],state=float(err[:24].max()),score=float(err[24:30].max()),
                counts=float(err[30:].max()))


def check_lattice():
    # Integrate exactly on all threshold cells, including a negative grid input.
    M,a=example(4)
    h=1/256
    for state in (a,np.array([.38,-.031,.0,.017]),np.array([.6,.01,-.006,-.001])):
        p=state%1
        w=np.linalg.matrix_power(np.eye(4)-h*M,13)@M
        mass,values=[],[]
        for bit in itertools.product([0,1],repeat=4):
            mass.append(np.prod(np.where(bit,p,1-p)))
            values.append(-np.sqrt(h)*(w@(np.array(bit)-p)))
        x=np.array(values)
        np.testing.assert_allclose(mass@x,0,atol=1e-16)
        np.testing.assert_allclose(mass@(x*x),h*(w*w)@(p*(1-p)),atol=1e-17)
        np.testing.assert_allclose(mass@(x**3),-h**1.5*(w**3)@(p*(1-p)*(1-2*p)),atol=1e-18)
    # The second read is not fresh, even at a. P(Q2' != 0) = eta/8.
    eta=h/2
    u=(np.arange(8192)+.5)/8192
    p=[np.mean(np.ceil(sign*eta/8-u)!=0) for sign in (-1,1)]
    np.testing.assert_allclose(p,[eta/8]*2)
    # Nonzero tight-mesh drift on the positive side for Q2.
    x=.125
    q=np.ceil(x-u)
    changes=[(np.ceil(x-eta*(q+sign/8)-u)-q).mean() for sign in (-1,1)]
    np.testing.assert_allclose(np.mean(changes),-15*eta/16)
    # Nonuniform short horizon. N=1 gives X=Y at every h.
    assert evaluate(.01)[0,0].sum()>0


def check_continuous():
    for tau in [.25,1.,2.]:
        b=evaluate(tau)
        np.testing.assert_allclose(b[0,:2].sum(1),direct(tau,65536),atol=5e-8)
        for ep in (0.,.25):
            np.testing.assert_allclose(evaluate(tau,ep),evaluate(tau,ep,168),atol=1.e-12)
    # Direct lower triangular kernel products vs the two recursive filters.
    z=np.random.default_rng(503941).normal(size=(4,48))
    dt=1/z.shape[1]
    from theory import k,L1,L2
    s=dt*np.arange(1,z.shape[1]+1)
    lag=s[:,None]-s
    G=abs(-np.sqrt(dt)/2*z@np.tril(k(lag+dt/2)).T)
    d=(L1*np.exp(-L1*(1-s))+L2*np.exp(-L2*(1-s)))/2
    K=np.tril(k(lag))
    H=2*dt*(G[:,None,:]*K[None,:,:])@K.T
    V=H.diagonal(axis1=1,axis2=2)-dt*K[0,0]**2*G
    C=H[:,:,-1]-dt*K[0,0]*K[-1]*G
    T=V[:,-1:]
    extra=(np.sqrt(((V-C*C/T)/T).clip(min=0))@d**2)*dt/(2*np.pi)
    v=conditional(z,1.)
    np.testing.assert_allclose(v[:,3],T[:,0],atol=1e-14)
    np.testing.assert_allclose(v[:,1],extra,atol=2e-10)


def test():
    check_lattice()
    check_continuous()
    with tempfile.TemporaryDirectory(dir='build') as td:
        for i,e in enumerate((0.,.125,.25)):
            r=dict(task='family',id=i,eps=e,h=1/128,N=83,n=128,R=2,key=990026400000+200*i)
            paths=[]
            for threads in (1,4):
                import os
                p=Path(td)/str(threads)
                subprocess.run(['build/paired',p],input=config(r),text=True,check=True,
                               env=dict(os.environ,OMP_NUM_THREADS=str(threads)))
                paths.append(p.read_bytes())
            assert paths[0]==paths[1]
            raw=np.frombuffer(paths[0],'<f8').reshape(r['n'],36)
            print(replay(r,raw[0]))
            # Original large and block arms, using supplied toy uniforms.
            from check import compare
            M,a=example(4,e)
            for j in range(3):
                u=stream(r['key']+j,r['N'],4)
                orig=compare((M,a,a,1,r['h'],None),np.repeat(u,2,axis=0),2)
                np.testing.assert_array_equal(orig[:2].reshape(2,-1),raw[j,:24].reshape(2,-1)[:,:8])
    print('Signed moments, kernels and replay passed.')


if __name__=='__main__':
    test()
