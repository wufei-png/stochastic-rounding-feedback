import numpy as np,ctypes,csv,json,time
from scipy.stats import qmc
from scipy.special import ndtr
from pathlib import Path
model=np.loadtxt('data/model.txt')
a=model[5]
H=model[:5];D=np.diag(np.diag(H));I=np.eye(5)
g=.25;eta=1/512
Ts=(1024,4160);Rs=(1,64,256,512,10000)
score={'H':(H,0*a),'D':(D,0*a),'test':(H-.05*I,-.05*a)}
lib=ctypes.CDLL('./sealed/flow.so')
arr=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
lib.flow.argtypes=[ctypes.c_int]*3+[arr]*4
lib.flow.restype=None
def slope(x,C,r):
    return C@(x-a)+r+np.diag(C)*g*(.5-(x/g)%1)
def summary(m,S,C,r):
    return r@(m-a)+.5*(m-a)@C@(m-a)+.5*np.sum(S*C)
def gaussian_v(m,V):
    # derivative jumps 2*g at each lattice point
    f=(m/g)%1
    sig=np.sqrt(np.maximum(np.diag(V),1.e-300))
    k=max(2,int(np.ceil(10*np.max(sig)/g))+1)
    u=g*(np.arange(-k,k+1)[:,None]-f)
    z=abs(u)/sig
    with np.errstate(over='ignore'):
        plus=(sig*np.exp(-.5*z*z)/np.sqrt(2*np.pi)-np.abs(u)*ndtr(-z)).sum(0)
    return np.maximum(g*g*f*(1-f)-np.diag(V)+2*g*plus,0.)
def fresh(M):
    P=I-eta*M
    m=np.zeros(5);V=np.zeros((5,5));ref={};path=[]
    for t in range(1,max(Ts)+1):
        path.append(m)
        V=P@V@P.T+eta**2*(M*gaussian_v(m,V))@M
        m=a+P@(m-a)
        if t in Ts:
            assert np.max(abs(m-(a-np.linalg.matrix_power(P,t)@a)))<1.e-12
            ref[t]=(m,V+np.diag(gaussian_v(m,V)))
    return ref,np.array(path)
def exogenous(M,path,t,R):
    # min(p,q)-p*q covariance on the deterministic teacher sequence
    P=I-eta*M
    G=np.empty((t,5,5));G[-1]=-eta*M
    for i in range(t-2,-1,-1):G[i]=P@G[i+1]
    V=np.zeros((5,5))
    for s in range(0,t,R):
        m=min(R,t-s)
        for i in range(5):
            f=(path[s:s+m,i]/g)%1
            A=G[s:s+m,:,i]*g
            perm=np.argsort(f);p=f[perm];Y=A[perm]
            # Integral over the uniform input of sum Y*1{u<p}.
            integ=np.cumsum(Y[::-1],axis=0)[::-1];b=p@Y
            V+=integ.T@(np.diff(p,prepend=0)[:,None]*integ)-np.outer(b,b)
    mt=a-np.linalg.matrix_power(P,t)@a
    return (mt,V+np.diag(gaussian_v(mt,V)))
def diagonal(tab,t,R):
    rows=tab[(tab[:,0]==t)&(tab[:,1]==R)]
    assert np.array_equal(rows[:,2],np.arange(5))
    m=rows[:,3]
    return m,np.diag(rows[:,4]-m*m)
def integrals(M,T,R,ref):
    h=np.ascontiguousarray(np.vstack([M,a]))
    P=I-eta*M
    power=np.stack([np.linalg.matrix_power(P,min(T,R)),np.linalg.matrix_power(P,T%R)])
    n=4096;nb=(T+R-1)//R
    res=[]
    for sd in range(47001,47017):
        pts=qmc.Sobol(5*nb,seed=sd,scramble=True).random_base2(12)
        Y=np.empty((n,26))
        lib.flow(n,T,R,h,np.ascontiguousarray(pts),Y,power)
        assert np.isfinite(Y).all()
        x=Y[:,:5];d=Y[:,5:25].reshape(n,4,5)
        assert np.max(abs(x-ref[0]-d.sum(axis=1)))<3.e-11
        f=x/g%1
        m=x.mean(axis=0);S=(x-m).T@(x-m)/n+np.diag((g*g*f*(1-f)).mean(0))
        z={}
        for name,(C,r) in score.items():
            val=summary(m,S,C,r)-summary(*ref,C,r)
            terms=d.mean(axis=0)@slope(ref[0],C,r)
            # The block-start term has zero expectation. Use this identity
            # solely for component accounting, no control variate on endpoint.
            z[name]=np.r_[val,Y[:,-1].mean(),terms,val-terms.sum(),m,S.ravel()]
        res.append(z)
    return {k:np.stack([z[k] for z in res]) for k in score}
def write(name,rows):
    with open('sealed/'+name+'.csv','x') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def call(x):
    return 'worse' if x>=.001 else 'better' if x<=-.001 else 'undetermined'
def main():
    tab=np.loadtxt('sealed/scalar.txt')
    preds=[];bases=[];qr=[];mom=[];cp=[];cost={}
    full={};dx={}
    for arm,M in [('H',H),('D',D)]:
        start=time.process_time()
        ref,path=fresh(M)
        cost['F_gauss_'+arm]=time.process_time()-start
        for t in Ts:
            if arm=='D':
                ref[t]=diagonal(tab,t,1)
            for R in Rs:
                if R==1:
                    out={k:np.zeros((16,37)) for k in score}
                else:
                    start=time.process_time()
                    out=integrals(M,t,R,ref[t])
                    cost[f'flow_{arm}_{t}_{R}']=time.process_time()-start
                if arm=='H' and R!=1:
                    start=time.process_time()
                    em=exogenous(H,path,t,R)
                    cost[f'linear_{t}_{R}']=time.process_time()-start
                for k,(C,r) in score.items():
                    val=out[k];p=val.mean(0);se=val.std(axis=0,ddof=1)/4
                    dd=summary(*diagonal(tab,t,R),C,r)-summary(*diagonal(tab,t,1),C,r)
                    point=p[0] if arm=='H' else dd
                    native=-point if t%R==0 else 'NA'
                    row=dict(train=arm,eval=k,T=t,R=R,delta=point,sign=call(point) if R>1 else 'equal',B=-point,A=native,
                             A_minus_B=0 if t%R==0 else 'NA',flow=p[0],flowSE=se[0],return_share=p[1],
                             hold=p[2],start_check=p[3],first=p[4],return_linear=p[5],nonlinear=p[6],shareSE=se[1],returnSE=se[5])
                    preds.append(row);full[arm,k,t,R]=point
                    if arm=='H':
                        lti=summary(*em,C,r)-summary(*ref[t],C,r) if R>1 else 0
                        dx[k,t,R]=dict(eval=k,T=t,R=R,zero=0,diagonal=dd,linear=lti)
                    else:
                        dx[k,t,R].update(scalar_flow=p[0])
                        bases.append(dx[k,t,R])
                    if k=='H':
                        for j,z in enumerate(val):
                            qr.append(dict(train=arm,T=t,R=R,seed=47001+j,delta=z[0],share=z[1],return_linear=z[5]))
                        m,V=ref[t] if R==1 else (p[7:12],p[12:].reshape(5,5))
                        mom.append(dict(train=arm,T=t,R=R,mean=m.tolist(),export_cov_incl_between=V.tolist()))
    for t in Ts:
        for R in Rs:
            hh,dh,hd,dd=(full[x,y,t,R] for x,y in [('H','H'),('D','H'),('H','D'),('D','D')])
            for name,v in zip(['training_H','training_D','evaluation_H','evaluation_D','interaction'],
                                [hh-dh,hd-dd,hh-hd,dh-dd,hh-dh-hd+dd]):
                cp.append(dict(T=t,R=R,contrast=name,point=v,sign=call(v) if R>1 else 'equal'))
    for name,rows in [('predictions',preds),('baselines',bases),('contrasts',cp),('scrambles',qr)]:
        write(name,rows)
    for name,o in [('prediction_cost',cost),('flow_moments',mom)]:
        with open('sealed/'+name+'.json','x') as f:json.dump(o,f,indent=2)
if __name__=='__main__':main()
