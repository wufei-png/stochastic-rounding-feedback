"""Read-only reconstruction from raw validation files, without importing either scoring program."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.stats import t


def records(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def read_loss(x, a, c, g):
    # Diagonal by interpolation of the squared distance at adjacent codes.
    lower = np.floor(x/g)*g
    mass = (x-lower)/g
    diagonal = (1-mass)*(lower-a)**2 + mass*(lower+g-a)**2
    off = np.tril(c,-1)
    return .5*diagonal@np.diag(c) + np.sum(((x-a)@off)*(x-a),axis=1)


def reconstruct(folder, raw, second):
    frozen, results = folder/'frozen', folder/'results'
    inputs = json.loads((frozen/'problems.json').read_text())
    expected = {(v['id'],v['target']):v for v in records(results/'outcomes.csv')}
    scores = records(results/'score.csv')
    mx = 0.
    pairs = 0
    for r,stamp in zip(records(frozen/'predictions.csv'),records(results/'raw.csv'),strict=True):
        i = r['id']
        assert stamp['id']==i
        path = raw/'raw'/f'{int(i):02d}.f64'
        assert hashlib.sha256(path.read_bytes()).hexdigest()==stamp['sha']
        obj = inputs[r['task']]
        a,c = np.array(obj['a']),np.array(obj['C'])
        multiple = 27 if second else (16 if int(i)<16 else 18)
        n,d,g = int(r['n']),len(a),float(r['g'])
        data = np.memmap(path,dtype='<f8',mode='r',shape=(n,6*d+3))
        xs = data[:,:-3].reshape(n,6,d)
        ll = np.array([read_loss(x,a,c,g) for x in xs.transpose(1,0,2)])
        L,P,F = ll[::2]-ll[1::2]
        cl,cf,b = data[:,-3:].T
        dx,dy = ll[2:4]-ll[4:]
        mse = np.sum((xs[:,0]-xs[:,1])**2,axis=1)
        allvals = dict(rawL=L,rawP=P,rawF=F,rawGamma=dx-dy,large_cv=cl,fine_cv=cf,
                       L=L-cl,P=P-cl,F=F-cf,same=P-L,Gamma=dx-dy-cl+cf,change=L-F-cl+cf,
                       dx=dx,dy=dy,rms=mse,bracket=b,check=mse-b)
        quantile = t.ppf(1-.025/multiple,n-1)
        for name,z in allvals.items():
            row = expected.pop((i,name))
            check = np.array([float(row[k]) for k in ('value','lo','hi')])
            vals = z.mean()+np.array([0.,-1.,1.])*quantile*z.std(ddof=1)/np.sqrt(n)
            if name in ('rms','bracket'):
                vals=np.sqrt(np.maximum(vals,0.))
            mx=max(mx,abs(vals-check).max())
            pairs+=1
        for cell in (w for w in scores if w['id']==i):
            p=float(cell['pred'])
            name=cell['target']
            assert p==float(r.get(name+'_'+cell['model'],0))
            est=allvals[name].mean()
            loss=abs(p/np.sqrt(est)-1) if name=='rms' else abs(p-est)/(float(r['h']) if multiple==16 else 1.)
            assert abs(loss-float(cell['error']))<1.e-10
    assert not expected and mx<1.e-12
    print(str(folder),pairs,'mean and interval triples, max difference',mx)


if __name__=='__main__':
    reconstruct(Path('validation'),Path('runs/validation'),False)
    reconstruct(Path('validation/v2'),Path('runs/validation2'),True)
