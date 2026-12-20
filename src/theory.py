"""Prospective second moments and the continuous transition, independent of paths."""
from functools import lru_cache
import json
from pathlib import Path
import sys

import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm, expm_frechet
from scipy.signal import fftconvolve, lfilter
from scipy.special import ndtr

from common import regression, write, sha
from design import schedule, example, parameters, C, LEVELS


def covariance(M,a,x0,g,tau):
    """Lyapunov equations for two successive *unconditional* covariance matrices."""
    d = len(M)
    eig,U = np.linalg.eigh(M)
    q = U.T@(x0-a)
    def rhs(s, y):
        path = a+U@(np.exp(-eig*s)*q)
        f = (path/g)%1
        S,B=y.reshape(2,d,d)
        noise = np.stack([g**2*f*(1-f),g*np.sqrt(2/np.pi*np.maximum(0,S.diagonal()))])
        v = y.reshape(2,d,d)
        return ((M*noise[:,None,:])@M - M@v - v@M).ravel()
    sol=solve_ivp(rhs,(0,tau),np.zeros(2*d*d),method="DOP853",
                  rtol=1e-11,atol=2e-14,max_step=1/256)
    if not sol.success:
        raise RuntimeError(sol.message)
    return sol.y[:,-1].reshape(2,d,d)


def spectral(M,a,x0,g,tau):
    """Independent trapezoidal convolution of squared spectral kernels."""
    ts=np.arange(round(tau*4096)+1)/4096
    lam,U=np.linalg.eigh(M)
    ex=np.exp(-np.outer(ts,lam))
    m=a+(ex*(U.T@(x0-a)))@U.T
    k2=(((ex*lam)[:,None,:]*U)@U.T)**2
    def integrate(v):
        val=fftconvolve(k2,v[:,None,:],axes=0)[:len(ts)].sum(axis=2)
        return (val-.5*(k2@v[0]+v@k2[0].T))/4096
    f=(m/g)%1
    S=integrate(g*g*f*(1-f))
    B=integrate(g*np.sqrt(2/np.pi*np.maximum(0,S)))
    return np.sqrt([S[-1].sum(),B[-1].sum()])


@lru_cache(None)
def coefficients(name,tau,eps=0):
    if name in ('one','three','family'):
        d=dict(one=1,three=3,family=4)[name]
        M,a=example(d,eps)
        x0,g=a,1.
    else:
        M,a,*_=regression(name)
        x0,g=np.zeros_like(a),.25
    S,B=covariance(M,a,x0,g,tau)
    c0,c1=np.sqrt([S.trace(),B.trace()])
    c= spectral(M,a,x0,g,tau)
    diff=np.max(np.abs(c/[c0,c1]-1))
    assert diff<1e-4
    row=dict(task=name,tau=tau,eps=eps,fluctuation=c0,sync=c1,
             spectral0=c[0],spectral1=c[1],max_rel=diff,normal=0.,difference=0.,axis4=0.)
    if name in ("three","family") and eps==0:
        direction=(np.eye(len(a))[1]-np.eye(len(a))[2])/np.sqrt(2)
        row["difference"]=np.sqrt(direction@B@direction)
        row["axis4"]=np.sqrt(B[3,3]) if len(a)==4 else 0.
        row["normal"]=np.hypot(row["difference"],row["axis4"])
    return row,S,B


# In the orthonormal plus/minus basis the two blocks have the same spectrum.
RHO=np.sqrt(2)/4
L1,L2=1+RHO,1-RHO


def k(t):
    return (L1*np.exp(-L1*t)-L2*np.exp(-L2*t))/(2*np.sqrt(2))


def ell(t):
    def derivative(lam):
        return np.exp(-lam*t)*(1-lam*t)
    return .25*(derivative(L1)+derivative(L2)+
                (L1*np.exp(-L1*t)-L2*np.exp(-L2*t))/RHO)


def kernel_check():
    M,_=example(4)
    D=np.zeros_like(M)
    D[0,3]=D[3,0]=1
    worst=0.
    for s in np.linspace(0,1,19):
        P,F=expm_frechet(-M*s,-D*s)
        err=[(P@M)[1,0]-k(s),(P@M)[3,1]-k(s),(P@M)[3,2]+k(s),
             (F@M+P@D)[3,0]-ell(s)]
        worst=max(worst,max(abs(np.array(err))))
    assert worst<2e-14
    return worst


def bridge(n):
    # Right endpoint state from midpoint noise increments. Lambda shares the noise.
    t=np.arange(1,n+1)/n
    mid=t-.5/n
    lm=-.5*ell(1-mid)/np.sqrt(n)
    impulse=-.5*k(mid)/np.sqrt(n)
    v=lm@lm
    s2=np.cumsum(impulse**2)
    cross=fftconvolve(impulse,lm)[:n]
    rate=2*k(1-t)**2/n
    rate[-1]*=.5
    cond=np.maximum(0,s2-cross**2/v)
    def outer(diagonal):
        return rate@np.sqrt(diagonal)/(np.pi*np.sqrt(v))
    return lm,cross/v,rate,v,outer(cond),outer(s2),rate@np.sqrt(s2*2/np.pi)


def sample_curve(z,proposal,cs):
    """Gaussian regression on Lambda and t(3) importance sampling in that scalar."""
    n=z.shape[1]
    lm,beta,rate,v,*_=bridge(n)
    def mode(l):
        return l*np.exp(-l/(2*n))*lfilter([1.],[1.,-np.exp(-l/n)],z,axis=1)
    G=-(mode(L1)-mode(L2))/(4*np.sqrt(2*n))
    residual=G-(z@lm)[:,None]*beta
    ans=[]
    for c in cs:
        scale=min(.25,.06/c) if c else .25
        x=proposal*scale
        weight=(np.exp(-.5*x*x/v)/np.sqrt(2*np.pi*v) *
                (np.sqrt(3)*np.pi/2)*scale*(1+proposal**2/3)**2)
        sd=np.sqrt(abs(residual+x[:,None]*beta)@rate)
        y=abs(x)*c
        w=y/sd
        excess=np.sqrt(2/np.pi)*sd*np.exp(-w*w/2)-2*y*ndtr(-w)
        ans.append(weight*excess)
    # Independent estimator at zero without regression or importance weights.
    ans.append(np.sqrt(2/np.pi*(abs(G)@rate)))
    return np.stack(ans,axis=1)


def curve(npaths,dest):
    cs=sorted(set(C+[c*2**.25 for c in C]+[.0625,.25,.75,1.5,3,6,8,12,16,24,32,48,64]))
    rng=np.random.default_rng(202612207)
    rows=[]
    for i in range(0,npaths,256):
        z=rng.standard_normal((min(256,npaths-i),1024))
        p=rng.standard_t(3,len(z))
        fine=sample_curve(z,p,cs)
        coarse=sample_curve(z.reshape(len(z),256,4).sum(2)/2,p,cs)
        rows.append(np.stack([fine,coarse],axis=1))
    u=np.concatenate(rows)
    stats=[]
    def se(x):
        return x.std(ddof=1)/np.sqrt(len(x))
    for j,c in enumerate(cs):
        v,w=u[:,0,j],u[:,1,j]
        row=dict(c=c,psi=v.mean(),se=se(v),coarse=w.mean(),resolution=(v-w).mean(),
                 resolution_se=se(v-w),cpsi=c*v.mean(),gamma="",gamma_se="",gamma_resolution="")
        if c in C:
            g=.5*(u[:,:,j]-2**(-.75)*u[:,:,cs.index(c*2**.25)])
            row.update(gamma=g[:,0].mean(),gamma_se=se(g[:,0]),
                       gamma_resolution=(g[:,0]-g[:,1]).mean())
        stats.append(row)
    write(dest/"curve.csv",stats)
    _,S,B=coefficients('family',1)
    checks=dict(frechet_max_abs=kernel_check(),A_tau=2*np.sqrt(S[1,1]/(2*np.pi)),
                direct_zero=u[:,0,-1].mean(),direct_zero_se=se(u[:,0,-1]),B_mean_ode=B[3,3])
    for n in (256,1024,4096,16384,65536):
        _,_,_,var,true,wrong,eb=bridge(n)
        checks[str(n)]=dict(var_lambda=var,K_out=true,independent=wrong,B_mean=eb)
    assert abs(eb-B[3,3])<1e-8
    assert abs(true-checks["16384"]["K_out"])<1e-7
    (dest/"constants.json").write_text(json.dumps(checks,indent=2)+"\n")
    return {r["c"]:r for r in stats},checks


def main(dest,quick):
    dest.mkdir(parents=True,exist_ok=True)
    jobs=schedule(quick)
    write(dest/"jobs.csv",jobs)
    hashes={}
    geometry=[]
    for name in ("airfoil","yacht","diabetes"):
        M,a,obj,_,dig=regression(name)
        hashes.update(dig)
        # A nonzero first derivative proves a coordinate moves off zero.
        eig=np.linalg.eigvalsh(M)
        for j,b in enumerate(obj[1]):
            geometry.append(dict(task=name,axis=j+1,velocity=b,
                                 min_eig=eig.min(),max_eig=eig.max(),source=int(abs(b)>1e-10)))
        assert np.min(abs(obj[1]))>1e-10
    write(dest/"geometry.csv",geometry)
    psi,checks=curve(1024 if quick else 65536,dest)
    coeff=[coefficients(name,t)[0] for name,t in
           [('yacht',2),('yacht',8),('diabetes',2),('one',1),('three',1),('family',1)]]
    write(dest/"coefficients.csv",coeff)
    rows=[]
    for job in jobs:
        name,N,R,c=map(job.get,['task','N','R','c'])
        if name in ("yacht","airfoil"):
            continue
        M,a,x,g,h,obj=parameters(job)
        tau=round(N*h)
        ep=max(0,c)*h**.25
        co=coefficients(name.split('_')[0],tau,ep)[0]
        f=co['sync']*h**.75
        y=psi[c] if c>=0 else None
        row=dict(id=job['id'],task=name,N=N,c=c,h=h,epsilon=ep,c_cap=.25/h**.25 if y else '',
                 rms=f,root=f*(N/LEVELS[0])**.25 if c<0 and tau==2 else '',
                 linear=f*(N/LEVELS[0])**(-.25) if c<0 and tau==2 else '',
                 normal=co['normal']*h**.75,xi=0.,gamma=0.,reuse='')
        if y:
            row.update(xi=h**.75*y['psi']/2,gamma=h**.75*y['gamma'],
                       reuse=np.sqrt(h)*(1-2**(-.5))*checks['A_tau'])
        rows.append(row)
    write(dest/"predictions.csv",rows)
    meta=dict(inputs=hashes,source={str(f):sha(f.read_bytes()) for f in map(Path,[
        'src/design.py','src/sim.cpp','src/theory.py','src/common.py','uv.lock','PROTOCOL.md'])},
              schedule=sha((dest/'jobs.csv').read_bytes()),quick=quick)
    (dest/'manifest.json').write_text(json.dumps(meta,indent=2)+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]),'--quick' in sys.argv)
