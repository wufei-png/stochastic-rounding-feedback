"""Paired, retrospective bracket audit on the existing regression streams."""
import json
from pathlib import Path
import subprocess
import tempfile
import numpy as np
from scipy.special import ndtr
from common import read, write, ci, put, sha
from design import parameters,schedule,spec

DEV=Path('runs/finite-extra')


def positive(x,s):
    # E[(N(0,s^2)-x)+] with x >= 0.
    u=x/np.maximum(s,1.e-100)
    return s*np.exp(-.5*u*u)/np.sqrt(2*np.pi)-x*ndtr(-u)


def expected_variance(x,s,g):
    # Periodic interpolation at every grid plane, including a plane through x.
    r=x%g
    distances=np.stack([r,g-r])
    total=positive(distances,s).sum(0)
    if 9*s.max()>g:
        for j in range(1,int(np.ceil(9*s.max()/g))):
            total+=positive(distances+j*g,s).sum(0)
    return (r*(g-r)-s*s+2*g*total).clip(min=0)


def compute(r,old):
    M,a,start,g,h,_=parameters(r)
    n,N,d=r['n'],r['N'],len(a)
    row=dict(job=r['id'],task=r['task'],m=N,tau=2,h=h,n=n)
    file=Path('runs/formal/raw')/('%02d.f64'%r['id'])
    stamp=json.loads(file.with_suffix('.json').read_text())
    assert stamp['spec']==sha(spec(r).encode()) and stamp['sha']==sha(file.read_bytes())
    oldpaths=np.fromfile(file,'<f8').reshape(n,3,2,d)
    x,y=oldpaths[:,0].transpose(1,0,2)
    with tempfile.TemporaryDirectory(dir=DEV) as td:
        path=Path(td)/'raw'
        subprocess.run(['build/bracket',path],input=spec(r),text=True,check=True)
        v=np.fromfile(path,'<f8')
    rec=v[:n*(4+d)].reshape(n,-1)
    profile=v[n*(4+d):].reshape(N,d,2)/n
    np.testing.assert_array_equal(rec[:,4:],x)
    mse=((x-y)**2).sum(1)/h**1.5
    t0=float(old['prediction'])**2/h**1.5
    np.testing.assert_allclose(float(old['large'])**2/h**1.5,mse.mean(),atol=1e-13)
    # Deterministic, mesh-specific Gaussian laws for Y and a closure for X.
    lam,Q=np.linalg.eigh(M)
    wt=((1-h*lam)**(2*np.arange(N-1,-1,-1)[:,None])*lam**2)@(Q.T**2)*np.sqrt(h)
    A=np.eye(d)-h*M
    sy,sx=np.zeros((2,d,d))
    ref=start.copy()
    sy_abs=sx_abs=sx_quad=wrap=0.
    for w in wt:
        ysd,xsd=np.sqrt(np.diag(sy)),np.sqrt(np.diag(sx))
        sy_abs+=w@(g*np.sqrt(2/np.pi)*ysd)
        sx_abs+=w@(g*np.sqrt(2/np.pi)*xsd)
        sx_quad+=w@np.diag(sx)
        if 9*xsd.max()>g:
            wrap+=w@(4*g*positive(g,xsd))
            assert 2*g>9*xsd.max()
        vy=(ref%g)*(g-ref%g)
        vx=expected_variance(ref,xsd,g)
        sy=A@sy@A.T+h*h*(M*vy)@M.T
        sx=A@sx@A.T+h*h*(M*vx)@M.T
        ref-=h*M@(ref-a)
    linear,quad,total,cross=rec[:,:4].T
    nx=(wt*g*np.sqrt(2/np.pi*profile[:,:,1])).sum()
    np.testing.assert_allclose((wt*profile[:,:,0]*g).sum(),linear.mean(),rtol=1e-10)
    np.testing.assert_allclose((wt*profile[:,:,1]).sum(),quad.mean(),rtol=1e-10)
    row.update(leading=t0,discrete_Y=sy_abs,gauss_X=nx,abs=linear.mean(),quadratic=quad.mean(),
               crossings=int(cross.sum()),closure=sx_abs-sx_quad+wrap)
    for key,z in dict(bracket=total,direct=mse,innovation=mse-total,
                      periodic=total-linear+quad).items():
        put(row,key,ci(z))
    terms=dict(mesh=sy_abs-t0,covariance=nx-sy_abs,shape=linear.mean()-nx,
               curvature=-quad.mean(),wrap=row['periodic'],noise=row['innovation'])
    np.testing.assert_allclose(sum(terms.values()),mse.mean()-t0,atol=1e-12)
    row.update({k+'_pct':100*v/t0 for k,v in terms.items()})
    row.update(lead_bias=np.sqrt(t0/total.mean())-1,closure_bias=np.sqrt(row['closure']/total.mean())-1)
    return row


if __name__=='__main__':
    DEV.mkdir(exist_ok=True,parents=True)
    v=read('results/mesh.csv')
    rows=[]
    for r in schedule():
        if r['task'] not in ('yacht_mesh','diabetes'):
            continue
        old=v[len(rows)]
        assert int(old['N'])==r['N'] and old['task']==r['task']
        print(r['id'],flush=True)
        rows.append(compute(r,old))
    write(DEV/'regression.csv',rows)
