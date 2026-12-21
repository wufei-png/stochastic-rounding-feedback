from data import *
import ctypes as ct
lib=ct.CDLL(str(Path("pre/fourier.so").resolve()))
ptr=np.ctypeslib.ndpointer(dtype='f8',flags='C_CONTIGUOUS')
lib.product.argtypes=[ct.c_int]*3+[ptr,ptr,np.ctypeslib.ndpointer(dtype='c16',flags='C_CONTIGUOUS'),ct.POINTER(ct.c_int)]
lib.product.restype=None
K=4096
def Y(T,R,W,m,M,a,opt):
    # Order is (block, input coordinate, sorted step or interval, output coordinate)
    d=len(a)
    p=np.mod(m[:T]/g,1).reshape(-1,R,d).transpose(0,2,1)
    B=(-eta*g*W).reshape(-1,R,d,d).transpose(0,3,1,2)
    order=np.argsort(p,axis=2)
    ps=np.take_along_axis(p,order,axis=2)
    Bs=np.take_along_axis(B,order[:,:,:,None],axis=2)
    prob=np.diff(ps,axis=2,prepend=0.,append=1.).reshape(-1,R+1)
    base=(B*(1.-p)[:,:,:,None]).sum(axis=2,keepdims=True)
    V=np.concatenate([base,base-Bs.cumsum(axis=2)],axis=2).reshape(-1,R+1,d)
    assert abs((V*prob[...,None]).sum(axis=1)).max()<1e-14
    assert abs(prob.sum(axis=1)-1).max()<1e-14
    cov=np.einsum('br,bri,brj->ij',prob,V,V)
    # Independent check using the two-phase identity (no interval sorting).
    direct_cov=np.zeros((d,d))
    for j in range(d):
        x=p[:,j]
        Z=np.minimum(x[:,:,None],x[:,None,:])-x[:,:,None]*x[:,None,:]
        C=B[:,j]
        direct_cov+=(C.transpose(0,2,1) @ Z @ C).sum(axis=0)
    errcov=abs(direct_cov-cov).max()
    assert errcov<1e-12
    F=np.empty((d,K),complex)
    errcf=0.
    seen=[]
    for i in range(d):
        an=2*np.pi/g*V[:,:,i]
        ix=np.argsort(-(an**2*prob).sum(axis=1))
        n=ct.c_int()
        lib.product(len(prob),R+1,K,np.ascontiguousarray(prob[ix]),np.ascontiguousarray(an[ix]),F[i],ct.byref(n))
        seen.append(n.value)
        for k in (1,2,3,4,7,13,31,107,521,2048,K):
            cf=((np.exp(1j*k*an)*prob).sum(axis=1)).prod()
            errcf=max(errcf,abs(cf-F[i,k-1]))
    assert errcf<5e-10
    ks=np.arange(1,K+1)
    terms=np.real(F*np.exp(2j*np.pi/g*m[T,:,None]*ks))/(ks**2*np.pi**2)
    v=g*g*(1/6-terms.sum(1))
    center=m[T]-a
    risk=opt+.5*(center@M@center+np.sum(M*cov)+np.diag(M)@v)
    halfdiff=g*g*.5*np.diag(M)@terms[:,K//2:].sum(1)
    return dict(T=T,R=R,cov=cov,Ev=v,risk=risk,errcov=errcov,errcf=errcf,half_minus_full=halfdiff,
                trunc_bound=g*g*np.trace(M)/(2*np.pi**2*K),nf=seen)
if __name__=='__main__':
    M,a,opt,m=model()
    A=np.eye(6)-eta*M
    results=[]
    for T in Ts:
        W=np.empty((T,6,6));W[-1]=M
        for k in range(T-2,-1,-1):
            W[k]=A@W[k+1]
        for R in Rs:
            out=Y(T,R,W,m,M,a,opt)
            print(T,R,out['risk'],out['errcov'],out['errcf'],out['half_minus_full'],out['trunc_bound'],flush=True)
            results.append(out)
    writefile('pre/exo.json',results)
