"""Tiny chains with exact rational transition probabilities, no simulation."""
from collections import defaultdict
from fractions import Fraction as F
import itertools
import math
from pathlib import Path
from common import write
from coefficient import evaluate

a=(F(1,2),F(0),F(0),F(0))


def delta(x,y):
    return tuple(r-s for r,s in zip(x,y))


def M(v):
    x,y,z,w=v
    return (x+(y+z)/4,y+(x+w)/4,z+(x-w)/4,w+(y-z)/4)


def transition(p,h,original):
    out=defaultdict(F)
    for state,prob in p.items():
        ref=state if original else a
        fl=[math.floor(x) for x in ref]
        for bit in itertools.product([0,1],repeat=4):
            q=tuple(F(b+l) for b,l in zip(bit,fl))
            mass=prob*math.prod(1-abs(z-x) for z,x in zip(q,ref))
            if mass:
                v=delta(state,a)
                e=delta(ref,q)
                out[delta(state,tuple(h*x for x in M(delta(v,e))))]+=mass
    assert sum(out.values())==1
    return out


def obs(p):
    D23,D4,L=F(0),F(0),F(0)
    for x,mass in p.items():
        v=delta(x,a)
        var=sum((z%1)*(1-z%1) for z in x)
        L+=mass*(sum(t*s for t,s in zip(v,M(v)))+var)/2
        D23+=mass*(abs(x[1])+abs(x[2]))/2
        D4+=mass*abs(x[3])/2
    return D23,D4,L


def exact():
    rows=[]
    for den in (8,32,128,512):
        h=F(1,den)
        px=py={a:F(1)}
        for n in range(1,6):
            px=transition(px,h,True)
            py=transition(py,h,False)
            u,v,L=delta(obs(px),obs(py))
            if n==2:
                assert u==-h*h*(1-h)/32 and v==h*h*(1-h/8)/32
            b=evaluate(float(h*n))[0,0].sum()
            rows.append(dict(N=n,h=h,tau=float(n*h),nx=len(px),ny=len(py),D23=u,D4=v,
                             poly=L-u-v,Xi=L,D23_h=float(u/h),B=b,Xi_h=float(L/h)))
    return rows


if __name__=='__main__':
    write(Path('runs/finite-extra/small.csv'),exact())
