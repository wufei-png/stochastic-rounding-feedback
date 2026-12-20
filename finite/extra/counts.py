"""Post-confirmation: replace continuous layer-2 noise by finite signed counts."""
from pathlib import Path
import numpy as np
from scipy.signal import lfilter
from common import read, write, ci, put
from theory import L1,L2,k
from plan import jobs,FROZEN
from score import raw


def spectra(z,tau,length,q):
    # Conditional on a midpoint discretisation of the first Brownian driver.
    dt=tau/z.shape[1]
    def mode(l):
        return l*np.exp(-l*dt/2)*lfilter([1.],[1.,-np.exp(-l*dt)],z,axis=1)
    mag=abs(mode(L1)-mode(L2))*np.sqrt(dt/32)
    mag[:,1:]=(mag[:,1:]+mag[:,:-1])*.5
    mag[:,0]*=.5
    impulse=k(tau-dt*(np.arange(z.shape[1])+.5))
    odd=np.arange(1,2*q,2)
    freq=odd*np.pi/length
    wt=2*length/(np.pi*odd)**2
    tail=length/4-wt.sum()
    jump=1-np.cos(np.outer(impulse,freq))
    half=1-np.cos(np.outer(impulse/2,freq))
    # Per axis intensity in one block in units of h. Unit amp corresponds to k.
    output=[]
    for m in (4096,16384,65536):
        p=mag*np.sqrt(m)
        lose=.5*(np.minimum(p,7/16)+np.minimum(p,9/16))
        new=1/32+.5*np.maximum(1/16-p,0)
        a=2*dt*p
        u=2*dt*(p-lose)
        v=2*dt*(lose+new)
        num=a.sum(1)
        zero=np.exp(-num)
        zero_b=np.exp(-(u+v).sum(1))
        V=a@impulse**2
        Vb=(u+.25*v)@impulse**2
        gaussian=np.sqrt(V/(2*np.pi))
        gauss_b=np.sqrt(Vb/(2*np.pi))
        cf=np.exp(-(a@jump))
        cb=np.exp(-(u@jump+v@half))
        fresh=(1-cf)@wt+(1-zero)*tail
        block=(1-cb)@wt+(1-zero_b)*tail
        output.append(np.column_stack([num,zero,zero_b,gaussian,fresh-gaussian,
                                       block-fresh,gauss_b-gaussian,V,Vb]))
    return np.stack(output,axis=1)


def estimate(tau,seed):
    rng=np.random.default_rng(seed)
    stats=[]
    for j in range(32):
        z=rng.normal(size=(256,512))
        main=spectra(z,tau,8,512)
        low=spectra(z.reshape(256,128,4).sum(2)/2,tau,8,512)
        stats.append(np.stack([main,low],axis=1))
        if j==0:
            freq=spectra(z,tau,8,1024)
            width=spectra(z,tau,16,1024)
            err=np.maximum(abs(freq-main),abs(width-main)).mean(0)
    f,c=np.concatenate(stats).transpose(1,2,3,0)
    for i,m in enumerate((4096,16384,65536)):
        row=dict(tau=tau,m=m,seed=seed,paths=8192,quadrature=err[i,4:6].max())
        for j,name in enumerate(['events','atom','atom_block','normal','penalty','reuse','reuse_normal','var','var_block']):
            row[name]=f[i,j].mean()
            row[name+'_se']=f[i,j].std(ddof=1)/np.sqrt(len(f[i,j]))
            row[name+'_mesh']=(f[i,j]-c[i,j]).mean()
        yield row


def run():
    results=[]
    dev=Path('runs/finite-extra')
    for i,tau in enumerate([.25,2.]):
        g=next(r for r in read(FROZEN/'gaussian.csv') if float(r['tau'])==tau)
        for row in estimate(tau,74265530+i):
            m=row['m']
            r=next(q for q in jobs() if q['tau']==tau and q['m']==m and q['eps']==0.)
            a=raw(r)
            x,b=m*a[:,11],m*a[:,23]
            v=float(g['EH2'])*np.sqrt(m)
            lead=float(g['lead'])*m**.25
            off=.5*abs(x)
            e2=np.mean(x*x)
            stdev=np.sqrt(e2/v)
            corrected=lead*stdev
            shape=off.mean()-corrected
            influence=off-corrected*(1+.5*(x*x/e2-1))
            row.update(lead=lead,expected_second=v,scale_term=corrected-lead)
            for name,data in dict(obs=off,obs_minus_lead=off-lead,observed_reuse=(abs(b)-abs(x))/2,
                                  observed_atom=(x==0)*1.,observed_atom_block=(b==0)*1.,
                                  obs_second=x*x,obs_second_block=b*b,shape=influence).items():
                put(row,name,ci(data))
            np.testing.assert_allclose(shape,row['shape'],atol=1e-14)
            results.append(row)
    write(dev/'counts.csv',results)


if __name__=='__main__':
    run()
