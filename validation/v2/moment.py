"""Iterate a Gaussian mean and covariance at block starts. No discrete chain samples."""
import numpy as np
from regression import expected_variance
from common import risk

def bar(m,V,M,a,g):
    d=np.diagonal(V,axis1=-2,axis2=-1)
    val=risk(m,(M,M@a,0),g,False)
    return val+.5*(V*M).sum((-2,-1))+.5*expected_variance(m,d.clip(min=0)**.5,g)@M.diagonal()

def ycov(n,h,R,M,x,a,g):
    eta=h/R
    A=np.eye(len(x))-eta*M
    D=np.linalg.matrix_power(A,R)
    H=np.array([np.linalg.matrix_power(A,R-j-1)@M*eta for j in range(R)])
    V=np.zeros_like(M)
    for k in range(n):
        p=[]
        for _ in range(R):
            p.append((x/g)%1)
            x=x-eta*M@(x-a)
        p=np.array(p)
        cv=g*g*(np.minimum(p[:,None],p[None,:])-p[:,None]*p[None,:])
        V=D@V@D.T+np.einsum('rij,rsj,slj->il',H,cv,H)
    return bar(x,V,M,a,g)

def gaussian(r,model,seed,B=8,m=512):
    M,a,x,C=model
    assert np.array_equal(C,M)
    n,h,R,g=[r[k] for k in ('N','h','R','g')]
    d=len(a)
    def fresh(n,h):
        V=np.zeros_like(M)
        z=x.copy()
        A=np.eye(d)-h*M
        for k in range(n):
            v=expected_variance(z,np.sqrt(V.diagonal()),g)
            V=A@V@A.T+h*h*(M*v)@M
            z=z-h*M@(z-a)
        return bar(z,V,M,a,g)-ycov(n,h,1,M,x,a,g)
    eta=h/R
    A=np.eye(d)-eta*M
    D=np.linalg.matrix_power(A,R)
    mu=np.tile(x,(B,1))
    cov=np.zeros((B,d,d))
    rng=np.random.Generator(np.random.PCG64(seed))
    clips=0
    for k in range(n):
        e,U=np.linalg.eigh(cov)
        clips+=(e< -1e-12).sum()
        Z=(rng.standard_normal((B,m,d))*np.sqrt(e.clip(min=0))[:,None,:])@U.swapaxes(1,2)
        y=mu[:,None,:]+Z
        u=rng.random(y.shape)
        # b=exact one-block innovation relative to affine step, e0=centred frozen innovation
        old=y
        for j in range(R):
            q=g*np.ceil(y/g-u)
            if j==0:e0=-h*(q-y)@M
            y=y-eta*(q-a)@M
        b=y-a-(old-a)@D
        delta=b-e0
        shift=delta.mean(axis=1)
        v=expected_variance(mu,np.sqrt(cov.diagonal(axis1=1,axis2=2).clip(min=0)),g)
        cc=delta.swapaxes(1,2)@(Z@D+e0+delta*.5)/m
        cov=D@cov@D+h*h*(M*v[:,None,:])@M+cc+cc.swapaxes(1,2)-shift[:,:,None]*shift[:,None,:]
        mu=a+(mu-a)@D+shift
        rv,rot=np.linalg.eigh(cov)
        clips+=(rv< -1e-12).sum()
        cov=(rot*rv.clip(min=0)[:,None,:])@rot.swapaxes(1,2)
    L=fresh(n,h);F=fresh(n*R,eta)
    P=bar(mu,cov,M,a,g)-ycov(n,h,R,M,x,a,g)
    return P-L,P-F,int(clips)

if __name__=='__main__':
    from design7 import jobs,problem,frozen
    from common import read
    obs=read('validation/results/outcomes.csv')
    pred=read(frozen/'predictions.csv')
    for r in jobs()[16::3]:
        i=r['id']
        same,full,clips=gaussian(r,problem(r['task']),40277+i)
        p=pred[i]
        target=lambda k:float(next(a['value'] for a in obs if int(a['id'])==i and a['target']==k))
        print(i,'same observed se hybrid observedGamma full clips',*(round(z*1e6) for z in [same.mean(),target('same'),same.std()/8**.5,same.mean()+float(p['L_local'])-float(p['F_local']),target('Gamma'),full.mean()]),clips,flush=True)
