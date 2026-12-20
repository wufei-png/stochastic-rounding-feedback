"""Integrate only isolated local updates, Gaussian per-block backgrounds."""
from design7 import problem,jobs,write,base
import numpy as np
import struct,io,subprocess,sys

def block_input(r,n,R,h,key):
    g=r['g']
    M,a,x,C=problem(r['task'])
    d=len(x)
    A=np.eye(d)-M*(h/R)
    D=np.linalg.matrix_power(A,R)
    H=np.array([np.linalg.matrix_power(A,R-1-k)@M*(h/R) for k in range(R)])
    ref=np.zeros((n,5,d))
    T=np.empty((n,d,d)); P=T.copy(); pref=T.copy()
    suff=np.empty((n,d)); dec=suff.copy()
    m=x.copy()
    S=np.zeros((d,d))
    Q=np.zeros_like(T)
    for k in range(n):
        pref[k]=S
        ref[k,0]=m
        for i in range(R):
            m=m-(h/R)*(M@(m-a))
            ref[k,i+1]=m
        p=(ref[k,:R]/g)%1
        cov=g*g*(np.minimum(p[:,None],p[None,:])-p[:,None]*p[None,:])
        Q[k]=np.einsum('rij,rsj,slj->il',H,cov,H)
        S=D@S@D.T+Q[k]
    V=np.zeros((d,d)); B=np.eye(d)
    for k in range(n-1,-1,-1):
        P[k]=B
        T[k]=B@D
        suff[k]=np.sqrt(np.maximum(0,V.diagonal()))
        dec[k]=np.sqrt(np.maximum(0,(V+T[k]@pref[k]@T[k].T).diagonal()))
        V+=B@Q[k]@B.T
        B=T[k]
    np.testing.assert_allclose(V,S,atol=2e-12)
    e,U=np.linalg.eigh(pref)
    assert e.min()>-1e-12
    root=U*np.sqrt(e.clip(min=0))[:,None,:]
    arr=np.column_stack([v.reshape(n,-1) for v in [ref,root,P,T,suff,dec]])
    count=max(256,min(2048,65536//n))
    return struct.pack('<4iQdd',d,n,R,count,key,h,g)+M.tobytes()+C.tobytes()+a.tobytes()+arr.tobytes()

def estimate(r):
    n,h,R=r['N'],r['h'],r['R']
    L,P,F=[np.loadtxt(io.BytesIO(subprocess.check_output(['build/v7-local'],
        input=block_input(r,a,b,c,8194100000000000+1000*r['id']+100*j))))
         for j,(a,b,c) in enumerate([(n,1,h),(n,R,h),(n*R,1,h/R)])]
    assert np.isfinite([L,P,F]).all()
    v=dict(id=r['id'])
    for name,x in zip(['L','P','F','same','Gamma'],[L,P,F,P-L,P-F]):
        for j,key in enumerate(['local','ind']):
            v[name+'_'+key]=x[:,j].mean()
            v[name+'_'+key+'_se']=x[:,j].std(ddof=1)/4
    return v

if __name__=='__main__':
    dest=base/'precalc'
    dest.mkdir(parents=True,exist_ok=True)
    rows=[]
    for r in jobs():
        out=estimate(r)
        rows.append(out)
        print(r['id'],r['task'],out['Gamma_local'],out['Gamma_local_se'],flush=True)
        write(dest/'local.csv',rows)
