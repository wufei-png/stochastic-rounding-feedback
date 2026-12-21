"""Pre-specified deterministic response. No training RNG."""
from data import *
from scipy.special import ndtr, roots_legendre
from itertools import product
import csv
M,a,opt,m=model()
p=len(a);I=np.eye(p);H=M-np.diag(np.diag(M));J=np.diag(M)*g
A=I-eta*M
S=np.zeros((len(m),p,p))
powA=np.zeros_like(S);powA[0]=I
def phase(x):return x/g-np.floor(x/g)
def v(x):return g**2*phase(x)*(1-phase(x))
def phi(x): return np.exp(-.5*x*x)/np.sqrt(2*np.pi)
def density(z,s):return phi(z)/s
def grad(x):return M@(x-a)+J*(.5-phase(x))
for k in range(len(m)-1):
    S[k+1]=A@S[k]@A.T+eta*(M*v(m[k]))@M.T
    powA[k+1]=A@powA[k]
def gauss_v(x,s):
    # E v(x+sZ) via exact linear spline correction at each kink
    x,s=np.broadcast_arrays(x,s)
    val=v(x)-s*s
    sd=np.maximum(s,1e-100)
    L=int(np.ceil(12*sd.max()/g))+1
    r=x-np.rint(x/g)*g
    for k in range(-L,L+1):
        d=abs(r-k*g); z=d/sd
        val+=2*g*(s*phi(z)-d*ndtr(-z))
    return val
def gauss_risk(T,t):
    x=m[T];U=t*S[T]
    return opt+.5*((x-a)@M@(x-a)+(U*M).sum()+np.diag(M)@gauss_v(x,np.sqrt(U.diagonal())))
def slopes(T,t):
    x=m[T]; sd=np.sqrt(t*S[T].diagonal())
    assert sd.min()>0
    out=grad(x)
    knots=[]
    for i in range(p):
        grid=g*np.arange(np.floor((x[i]-12*sd[i])/g),np.ceil((x[i]+12*sd[i])/g)+1)
        z=(grid-x[i])/sd[i]
        out[i]+=J[i]*(ndtr(-z)-(grid<=x[i])).sum()
        knots.append([(b,w,density(w,sd[i])) for b,w in zip(grid,z) if abs(w)<=12])
    return out,knots
def two_tail(x,y,r,nodes):
    # cov(1{N1>x},1{N2>y}), rho=r. Plackett derivative integrated in arcsin coordinates.
    nodes,wt=nodes
    theta=np.arcsin(np.clip(r,-1,1))*.5
    angle=theta[:,None]*(1.+nodes)
    expo=-.5*(y*y+((x[:,None]-y*np.sin(angle))/np.cos(angle))**2)
    return theta/(2*np.pi)*(np.exp(expo)@wt)
class Drift:
    def __init__(self,j):
        mask=np.arange(p)!=j
        x=m[:-1,j]
        self.x=x; self.j=j
        self.l=g*np.floor(x/g)
        self.c=J[j];self.b=M[j,j]
        # d=f_i(l,q_-) is computed as -(b*l+q_- M_- - M_i a)
        pats=np.array(list(product((0.,1.),repeat=p-1)))
        prob=np.ones((len(x),len(pats)))
        frac=phase(m[:-1,mask])
        for r in range(p-1):
            prob*=np.where(pats[:,r]==1,frac[:,r,None],1-frac[:,r,None])
        assert abs(prob.sum(1)-1).max()<2e-14
        self.prob=prob
        self.offset=((m[:-1,mask]-g*frac)@M[j,mask])[:,None]+g*pats@M[j,mask]-M[j]@a
        self.center=m[:-1,mask]@M[j,mask]-M[j]@a
        self.memo={}
        self.base=self.b*(x-self.l[:,None].T).ravel()[:,None]-self.clip(0)
        self.mid=self.base-.5*self.jump(0)*(self.x==self.l)[:,None]
    def clip(self,i):
        if i not in self.memo:
            r=self.c+self.b*(self.l+i*g)
            full=(np.clip(r[:,None]+self.offset,0,self.c)*self.prob).sum(1)
            scalar=np.clip(r+self.center,0,self.c)
            self.memo[i]=np.column_stack([full,scalar])
        return self.memo[i]
    def jump(self,i):
        return -self.c-self.clip(i)+self.clip(i-1)
drift=[Drift(j) for j in range(p)]
def local(d,T,sigma):
    mu=d.base[:T].copy()
    deriv=np.ones_like(mu)*d.b
    L=int(np.ceil(12*sigma.max()/g))+1
    jumps=[]
    for k in range(-L,L+1):
        dist=d.l[:T]+k*g-d.x[:T]
        ix=np.flatnonzero((abs(dist)<=12*sigma)&(sigma>0))
        if not len(ix):continue
        z=dist[ix]/sigma[ix]
        val=d.jump(k)[ix]
        mu[ix]+=val*(ndtr(-z)-(dist[ix]<=0))[:,None]
        deriv[ix]+=val*density(z,sigma[ix])[:,None]
        jumps.append((ix,z,val))
    mu[sigma==0]=d.mid[:T][sigma==0]
    return mu,deriv,jumps
def correction(T,R,order):
    t=eta*R
    nodes=roots_legendre(order)
    u,knots=slopes(T,t)
    W=powA[T-1::-1]@M
    cov=t*S[:T]@powA[T:0:-1].transpose(0,2,1)
    sx=np.sqrt(t*S[:T].diagonal(axis1=1,axis2=2))
    sf=np.sqrt(t*S[T].diagonal())
    diagWHW=(W*(H@W)).sum(axis=1)
    ks=[];dterm=np.zeros((T,p,2))
    uncond=gauss_v(m[:T],sx)-v(m[:T])
    var0=diagWHW*uncond
    var1=np.zeros_like(var0)
    for j,d in enumerate(drift):
        mu,deriv,jumps=local(d,T,sx[:,j])
        ks.append(mu)
        for i in range(p):
            # Gradient = constant + H_i centered terminal + J_i sum of indicator differences.
            ew=u[i]*mu+deriv*((cov[:,j,:]@H[i])[:,None])
            cross=cov[:,j,i]; scaled=cross/sf[i]
            condsd=np.sqrt(np.maximum(0,sx[:,j]**2-scaled**2))
            rho=scaled/np.maximum(sx[:,j],1e-100)
            assert abs(rho).max()<1+1e-10
            for b,y,pdf in knots[i]:
                zeta=(d.b*cross*pdf)[:,None]*np.ones((1,2))
                if R>1:
                    for ix,z,kap in jumps:
                        zeta[ix]+=kap*two_tail(z,y,rho[ix],nodes)[:,None]
                ew+=J[i]*zeta
                var1[:,j]+=J[i]*W[:,i,j]**2*pdf*(gauss_v(m[:T,j]+scaled*y,condsd)-v(m[:T,j]))
            dterm[:,j]+=W[:,i,j,None]*ew
    D=-(t-eta)*eta/2*dterm.sum(0)
    V0=t*eta/2*var0.sum(0)
    V1=t*eta/2*var1.sum(0)
    mean=-(t-eta)*eta/2*np.einsum('kij,kjq->iq',W,np.stack(ks,axis=1))
    return dict(T=T,R=R,drift=D.sum(0),variance=(V0+V1).sum(),drift_by_input=D,
                var_off=V0,var_kink=V1,mean=mean,terminal_sd=sf,slope=u)
def regular(T):
    K=np.stack([d.mid[:T] for d in drift],axis=1)
    B=-eta/2*np.einsum('kij,kjq->iq',powA[T-1::-1]@M,K)
    u=grad(m[T])-J*.5*(phase(m[T])==0)
    y=.5*(H*S[T]).sum()
    return B,u,y
def run():
    exo=json.loads(Path('pre/exo.json').read_text())
    E={(e['T'],e['R']):e['risk'] for e in exo}
    points=[]; extra=[]; arms=[]
    for T in Ts:
        B,u,y=regular(T)
        for R in Rs:
            t=R*eta;delta=t-eta
            x=correction(T,R,64)
            xlow=correction(T,R,32)
            quad=max(abs(x['drift']-xlow['drift']))
            assert quad<1e-7
            D,D0=x['drift'];V=x['variance']
            x.update(quad_err=quad,ref=m[T],S=S[T],B=B,open_grad=u,open_y_coeff=y)
            extra.append(x)
            ep=E[T,R]
            arms.append(dict(T=T,R=R,Y=ep,X=ep+D+V,Xscalar=ep+D0+V,D=D,Dscalar=D0,V=V,xi=D+V))
            if R==1:
                Vref=V;continue
            e=ep-E[T,1]
            z=gauss_risk(T,t)-gauss_risk(T,eta)
            o=delta*y
            gam=delta*u@B
            P=D+V-Vref;L=D0+V-Vref
            row=dict(T=T,R=R,Y= e,Yg=z,Yopen=o,GammaP=P,GammaS=L,GammaS0=D0,
                     GammaOpen=gam[0],GammaOpenScalar=gam[1],XP=e+P,XS=e+L,XS0=e+D0,
                     XE=e,XG=z,XOpen=o+gam[0],D=D,Dscalar=D0,Vdiff=V-Vref)
            print(' '.join(f'{k}={v:.8g}' for k,v in row.items()),flush=True)
            points.append(row)
    writefile('pre/details.json',extra)
    for name,items in [('points',points),('arms',arms)]:
        with open(f'pre/{name}.csv','w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=items[0].keys())
            w.writeheader();w.writerows(items)
if __name__=='__main__':run()
