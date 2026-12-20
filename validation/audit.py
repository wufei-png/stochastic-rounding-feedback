"""Independent reconstruction from pre-existing 3d536e4 streams, run at repository root."""
from pathlib import Path
import csv, json, hashlib
from fractions import Fraction as Q
from itertools import product
import numpy as np
from scipy.stats import t

def table(name):
    with open(name) as f:
        return list(csv.DictReader(f))

def raw(folder,r,width):
    p=Path('runs',folder,'raw',f"{int(r['id']):02}.f64")
    assert hashlib.sha256(p.read_bytes()).hexdigest()==json.loads(p.with_suffix('.json').read_text())['sha']
    return np.fromfile(p,'<f8').reshape(int(r['n']),width)

def gaps(z,e,m,idx,j):
    # compute by linear interpolation of squares on lattice, bilinear off-diagonal
    def interp(v):
        x,y,b,w=v.T
        l=np.floor(v)
        squares=(l*l+(v-l)*(2*l+1)).sum(1)
        return (squares-x+.25)/2+((x-.5)*(y+b)+w*(y-b))/4+e*(x-.5)*w
    x,y=z[:,idx:idx+4],z[:,idx+4:idx+8]
    c=z[:,j:j+3]
    return m*(interp(x)-interp(y)-c.sum(1)/2), m*(abs(x[:,1:3])-abs(y[:,1:3])-c[:,:2]).sum(1)/2

def ci(v,k=1):
    a=v.mean()
    d=t.isf(.025/k,len(v)-1)*v.std(ddof=1)/np.sqrt(len(v))
    return np.round([a,a-d,a+d],9)

hist=table('finite/frozen/history.csv')
mx=0.
for r in table('frozen/jobs.csv'):
    if r['task']!='family':continue
    z=raw('formal',r,30)
    m=int(r['N'])
    e=float(r['c'])/m**.25
    L,B,F=[gaps(z,e,m,i,j)[0] for i,j in [(0,8),(11,8),(19,27)]]
    for a,v in zip(('large','block','fine','reuse','gamma'),(L,B,F,B-L,B-F)):
        row=next(u for u in hist if u['arm']==a and u['m']==r['N'] and float(u['c'])==float(r['c']))
        mx=max(mx,abs(float(row['Xi'])-v.mean()))
    if m==65536 and e==0:
        for name,v in zip(('large','block','fine','B-L','L-F','Gamma'),(L,B,F,B-L,L-F,B-F)):
            print(name,ci(v))
    assert abs((B-F)-(B-L)-(L-F)).max()<1e-12
pair=table('finite/results/paired.csv')
for r in table('finite/frozen/jobs.csv'):
    z=raw('finite',r,36)
    m=int(r['m'])
    for arm,i in [('fresh',0),('block',12)]:
        q,u=gaps(z,float(r['eps']),m,i,24)
        row=next(a for a in pair if a['arm']==arm and a['id']==r['id'])
        mx=max(mx,abs(q.mean()-float(row['Xi'])),abs(u.mean()-float(row['D23'])))
        if arm=='fresh' and float(r['eps'])==0:
            print(r['tau'],m,'D23',ci(u,6),'Xi',ci(q,10))
print('max difference 24+10',mx)
assert mx<1e-10
# Sum over code word histories, conditional on first bit +, remaining by reflection
for den in (2,3,8,32,128,512):
    h=Q(1,den)
    x=w=Q(0)
    for j,k,l in product([0,1],repeat=3):
        p=(1-h)/2 if j else (1+h)/2
        p*= (h/8)**(k+l)*(1-h/8)**(2-k-l)
        x+=p*abs(h*(k-Q(j,4)))
        w+=p*h*abs(k-l)/8
    y=(abs(1+(1-2*h))+abs(1-(1-2*h)))*h/16
    assert x-y==-h*h*(1-h)/32 and w==h*h*(1-h/8)/32
    print(den,(x-y)/h,w/h)
