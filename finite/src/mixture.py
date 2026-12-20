"""Continuous first driver only. Conditional covariance of the second layer."""
import numpy as np
from scipy.signal import lfilter
from theory import L1, L2
from jump import response


def conditional(z,tau,levels=(),order=12):
    n=z.shape[1]
    dt=tau/n
    s=dt*np.arange(1,n+1)
    def mode(l):
        return lfilter([l*np.exp(-l*dt/2)],[1.,-np.exp(-l*dt)],z,axis=1)
    g=abs(mode(L1)-mode(L2))*np.sqrt(dt/32)
    # Trapezoid convolutions of 2|G| with mode products for H(s), H(tau).
    def cross(a):
        def pair(b):
            r=np.exp(-(a+b)*dt)
            return (a*b*dt/8)*lfilter([1.,r],[1.,-r],g,axis=1)
        return pair(a)-(pair(L2 if a==L1 else L1))
    a,b = cross(L1),cross(L2)
    t=tau-s
    p,q=np.exp(-L1*t),np.exp(-L2*t)
    diagonal=(L1*p+L2*q)/2
    V=a+b
    C=a*p+b*q
    VT=V[:,-1:]
    lead=np.sqrt(VT[:,0]/(2*np.pi))
    assert V.min()>0
    rho=C/np.sqrt(V*VT)
    assert np.max(abs(rho))<1.000000001
    rho[:,-1]=1
    extra=np.sqrt((V/VT*(1-rho**2)).clip(min=0))@(diagonal**2)*(dt/(2*np.pi))
    shift=(np.arcsin(rho)@diagonal-np.pi/4)*dt/(4*np.pi)
    return np.column_stack([lead,extra,shift,VT[:,0],
                            *[response(V,C,VT,rho,diagonal,dt,m**(-.25),order) for m in levels]])


def gaussian(tau,npaths,panels,seed,levels=(),order=12):
    rng=np.random.default_rng(seed)
    rows=[]
    for start in range(0,npaths,256):
        z=rng.standard_normal((min(256,npaths-start),panels))
        f=conditional(z,tau,levels,order)
        c=conditional(z.reshape(len(z),-1,4).sum(2)/2,tau,levels,order)
        rows.append(np.stack([f,c,f-c],axis=1))
    x=np.concatenate(rows)
    out=dict(tau=tau,npaths=npaths,panels=panels,seed=seed,order=order)
    for p,v in zip(['','low_','diff_'],x.transpose(1,2,0)):
        for k0,y in zip(['lead','L4','J4','EH2',*[f"jump{m}" for m in levels]],v):
            out[p+k0]=y.mean()
            out[p+k0+'_se']=y.std(ddof=1)/np.sqrt(len(x))
    return out


if __name__=='__main__':
    for t in (.25,1,2):
        g=gaussian(t,4096,256,12744)
        print(t, {k:g[k] for k in ('lead','L4','J4','EH2','diff_L4')})


def continuous(dest):
    from common import write
    leads, responses = [], []
    levels = (4096,16384,65536)
    for i,tau in enumerate((.25,1.,2.)):
        leads.append(gaussian(tau,65536,512,41909671+i))
        counts=(8192,512)
        responses.append(gaussian(tau,*counts,41909771+i,levels))
        check=gaussian(tau,512,512,41909971+i,levels,12)
        fine=gaussian(tau,512,512,41909971+i,levels,24)
        for m in levels:
            gap=check[f'jump{m}']-fine[f'jump{m}']
            responses[-1][f'quad_diff{m}']=gap
            assert abs(gap)<.00003
        print(tau,leads[-1]['lead'],[responses[-1]['jump'+str(m)] for m in levels],flush=True)
    write(dest/'gaussian.csv',leads)
    write(dest/'jumps.csv',responses)


def repeat(tau,npaths,panels,seed,levels=(4096,16384,65536)):
    """Fourth-coordinate rare reads. Cost of one half-jump vs a full jump."""
    rng=np.random.default_rng(seed)
    def response_paths(z,u):
        dt=tau/z.shape[1]
        t=tau-dt*np.arange(1,z.shape[1]+1)
        d=.5*(L1*np.exp(-L1*t)+L2*np.exp(-L2*t))
        def filter_pair(noise):
            def mode(l):
                return lfilter([l*np.exp(-l*dt/2)],[1.,-np.exp(-l*dt)],noise,axis=1)
            return -(mode(L1)-mode(L2))*np.sqrt(dt/8)
        g=.5*filter_pair(z)
        rate=abs(g)
        rate[:,1:]+=abs(g[:,:-1])
        H=filter_pair(u*np.sqrt(rate))
        y=H[:,-1:]*np.sign(H)
        out=[]
        for m in levels:
            delta=m**(-.25)
            a=delta*d
            change=np.minimum(abs(H),delta/2)*(abs(y-a/2)-abs(y-a))
            out.append((change.sum(1)-.5*change[:,-1])*dt/(2*delta**2))
        return np.stack(out,axis=1)
    rows=[]
    for i in range(0,npaths,256):
        z,u=rng.standard_normal((2,min(256,npaths-i),panels))
        f=response_paths(z,u)
        c=response_paths(*[v.reshape(len(z),-1,4).sum(2)/2 for v in (z,u)])
        rows.append(np.stack([f,c,f-c],axis=1))
    x=np.concatenate(rows)
    out=dict(tau=tau,npaths=npaths,panels=panels,seed=seed)
    for p,v in zip(['','low_','diff_'],x.transpose(1,2,0)):
        for m,y in zip(levels,v):
            out[p+str(m)]=y.mean()
            out[p+str(m)+'_se']=y.std(ddof=1)/np.sqrt(len(x))
    return out
