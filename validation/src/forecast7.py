"""Continuous and finite covariance forecasts. No discrete samples."""
from functools import lru_cache
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from scipy.special import roots_legendre
from design7 import problem, jobs, base, links, write
from itertools import product
from common import read
from regression import expected_variance
from theory import covariance, spectral

@lru_cache(None)
def asym(t,g,tau,order):
    M,a,x,C=problem(t)
    d=len(x)
    lam,U=np.linalg.eigh(M)
    def path(s):return a+U@(np.exp(-s*lam)*(U.T@(x-a)))
    def rhs(s,v):
        m=path(s)
        p=(m/g)%1
        if t in links:p[2:]=0
        S=v.reshape(d,d)
        return ((M*(g*g*p*(1-p)))@M-M@S-S@M).ravel()
    sol=solve_ivp(rhs,(0,tau),np.zeros(d*d),method='DOP853',rtol=3.e-11,atol=5.e-16,
                  dense_output=True,max_step=tau/256)
    assert sol.success
    S=sol.y[:,-1].reshape(d,d)
    sd=np.sqrt(np.diag(S))
    assert min(sd)>1.e-6
    z=path(tau)
    if t not in links:
        assert min(np.abs(z/g-np.round(z/g)))>1e-9
    grad=M@(z-a)+np.diag(M)*(g/2-z%g)
    active=np.arange(2 if t in links else d)
    bits=np.array(list(product([0.,1.],repeat=len(active))))
    def integrand(s):
        m=path(s)
        if t in links:m[2:]=0.
        p=m[active]%g/g
        lower=m.copy()
        lower[active]-=g*p
        prob=np.prod(np.where(bits,p,1-p),axis=1)
        vals=(M@(lower-a))+(g*bits)@M[:,active].T
        jump=g*np.diag(M)
        if t in links:
            V=sol.sol(s).reshape(d,d)
            P=(U*np.exp((s-tau)*lam))@U.T
            K=P@M
            b=V.diagonal()[2:,None]
            c=(V@P)[2:,2:]
            w=sd[None,2:]
            assert min(b[:,0])>0
            rho=c/(np.sqrt(b)*w)
            assert np.max(abs(rho))<1+1e-7
            B=np.sqrt(np.maximum(b-(c/w)**2,0))/w
            fact=(K[2:,2:].T**2)*g**2/(2*np.pi)
            def D(y):
                v=vals[:,2:]+y*jump[2:]
                return prob@(np.maximum(v+jump[2:],0)-np.maximum(-v,0))
            amp=(D(0)-D(-1))/2
            drift=(g/4*amp[:,None]*K[2:,2:].T*2/np.pi*np.arcsin(rho.clip(-1,1))).sum()
            return np.array([(B*fact).sum(),(np.sqrt(b)/w*fact).sum(),drift])
        lo=vals-bits*jump
        D=prob@(np.maximum(lo+jump,0)-np.maximum(-lo,0))
        K=(U*(lam*np.exp((s-tau)*lam)))@U.T
        return np.array([0,0,.5*grad@K@(D-M@(m-a))])
    # split quadrature at reference crossings
    ts=np.linspace(0,tau,2049)
    trace=np.array([path(s)[active] for s in ts])
    cuts={0.,tau}
    for k,j in zip(*np.nonzero(np.diff(np.floor(trace/g),axis=0))):
        level=g*max(np.floor(trace[k,j]/g),np.floor(trace[k+1,j]/g))
        q=brentq(lambda s:path(s)[j]-level,ts[k],ts[k+1])
        if 1e-10<q<tau-1e-10:cuts.add(q)
    a0,w0=roots_legendre(order)
    ans=np.zeros(3)
    for lo,hi in zip(sorted(cuts),sorted(cuts)[1:]):
        for v,w in zip(a0,w0):
            u=(v+1)*np.pi/4
            ans+=integrand(lo+(hi-lo)*np.sin(u)**2)*((hi-lo)*w*np.pi/4*np.sin(2*u))
    return (*ans,(g*np.diag(M)[2:]/sd[2:]).max() if t in links else 0.)

@lru_cache(None)
def leading(t,g,tau):
    M,a,x,C=problem(t)
    V,B=covariance(M,a,x,g,tau)
    val=np.sqrt(np.trace(B))
    err=abs(val-spectral(M,a,x,g,tau)[1])
    assert err/val<1e-4
    return val,err

@lru_cache(None)
def closures(t,g,h,n):
    M,a,m,C=problem(t)
    A=np.eye(len(m))-h*M
    S=np.zeros((2,len(m),len(m)))
    totals=np.zeros(2)
    l,U=np.linalg.eigh(M)
    weights=(l**2*(1-h*l)**(2*np.arange(n-1,-1,-1)[:,None]))@(U.T**2)
    for w in weights:
        sig=np.sqrt(np.maximum(S.diagonal(axis1=1,axis2=2),0))
        totals+=expected_variance(np.zeros_like(sig),sig,g)@w
        v=np.array([(m%g)*(g-m%g),expected_variance(m,sig[1],g)])
        S=A@S@A.T+h*h*(M*v[:,None,:])@M
        m=m-h*M@(m-a)
    return h*np.sqrt(totals)

def calculate(r):
    t,g,h,n,R=[r[k] for k in ('task','g','h','N','R')]
    tau=h*n
    B,U,D,scale=asym(t,g,tau,64)
    check=np.max(abs(np.array(asym(t,g,tau,32))-[B,U,D,scale]))
    s,e=leading(t,g,tau)
    y,x=closures(t,g,h,n)
    d=dict(**r,B=B,U=U,drift=D,check=check,chi=scale*np.sqrt(h),
           rms_lead=h**.75*s,rms_check=h**.75*e,rms_y=y,rms_closed=x)
    for name,b in [('limit',B),('free',U),('cal',.770*U)]:
        L,F=h*b,h/R*b
        delta=(h-h/R)*D
        for target,z in zip(('L','P','F','same','Gamma'),(L,L+delta,F,delta,L+delta-F)):
            d[target+'_'+name]=z
    return d

if __name__=='__main__':
    dest=base/'precalc'
    dest.mkdir(parents=True,exist_ok=True)
    rows=[]
    for r in jobs():
        row=calculate(r)
        rows.append(row)
        print(r['id'],r['task'],*(round(row[k],7) for k in ('chi','B','drift','check','Gamma_limit')),flush=True)
        write(dest/'deterministic.csv',rows)
