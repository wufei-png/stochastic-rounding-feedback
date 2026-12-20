"""Extra numerical checks after the formal batch, independent of primary scoring."""
from pathlib import Path
import json
import numpy as np
from analyze import arms
from common import read,write,sha
from design import schedule,parameters
from check import direct


MASK=2**64-1


def permute(z):
    z=((z^(z>>30))*0xbf58476d1ce4e5b9)&MASK
    z=((z^(z>>27))*0x94d049bb133111eb)&MASK
    return z^(z>>31)


def stream(key,rows,d):
    def rot(a,b):
        return ((a<<b)|(a>>(64-b)))&MASK
    a,b,c,e=[permute((permute(key)+k*0x9e3779b97f4a7c15)&MASK) for k in range(1,5)]
    out=np.empty((rows,d))
    for row in out:
        for j in range(d):
            value=(rot(5*b & MASK,7)*9)&MASK
            row[j]=((value>>12)+.5)/2**52
            temp=(b<<17)&MASK
            c ^= a
            e ^= b
            a,b,c,e=a^e,b^c,c^temp,rot(e,45)
    return out


def scalar(N):
    # X_k-a = h*l/2. The probability of increasing l by one is .5-h*l/2.
    # Common-threshold innovation variance conditional on X is |z| - z^2.
    h=1/N
    prob=np.array([1.])
    mse=0.
    for k in range(N):
        z=h/2*np.arange(-k,k+1,2)
        mse=(1-h)**2*mse+h*h*prob@(np.abs(z)-z*z)
        new=np.zeros(k+2)
        new[:-1]+=prob*(.5+z)
        new[1:]+=prob*(.5-z)
        prob=new
    np.testing.assert_allclose(prob.sum(),1.,atol=5e-13,rtol=0)
    return np.sqrt(mse)


def run_audit(base):
    geometry=read(base/'tables/geometry.csv')
    records=[]
    for job in schedule():
        name,N=job['task'],job['N']
        if name in ('yacht','airfoil') or job['c'] not in (-1,0,1,4):
            continue
        model=parameters(job)
        d=len(model[0])
        block=job['R']
        z=arms(base,job,d)[0][0]
        # First source, all arms. No resampling or tolerance-based exclusion.
        u=stream(job['key'],N*block,d)
        ref=[direct(model,u[::block],1,model[4])]
        if block>1:
            ref.extend([direct(model,u,r,model[4]/block) for r in (block,1)])
        err=float(np.max(abs(z-np.array(ref))))
        row=dict(id=job['id'],task=name,N=N,c=job['c'],max_abs=err,
                 exact_rms='',sample_rms='',sample_lo='',sample_hi='')
        if name=='one' and N<=4096:
            g=next(r for r in geometry if r['task']==name and int(r["N"])==N)
            row.update(exact_rms=scalar(N),sample_rms=float(g["sync"])/N**.75,
                       sample_lo=float(g["sync_lo"])/N**.75,sample_hi=float(g["sync_hi"])/N**.75)
        records.append(row)
    write(base/'audit.csv',records)
    if max(r['max_abs'] for r in records)>1e-10:
        raise ArithmeticError("Inspect long-double path discrepancies before interpretation")


if __name__=='__main__':
    base=Path("runs/formal")
    assert json.loads((base/'latest.json').read_text())["status"]=="complete"
    run_audit(base)
