from pathlib import Path
from design import example, spec

ROOT=Path('finite')
FROZEN=ROOT/'frozen'
BASE=Path('runs/finite')
TAUS=(.25,1.,2.)


def jobs():
    rows=[]
    for e in (0.,.25):
        for t in (.25,2.):
            for m in ((4096,16384,65536) if not e else (4096,65536)):
                i=len(rows)
                n=65536 if t==.25 and not e else 32768
                rows.append(dict(id=i,task='family',tau=t,eps=e,m=m,h=1/m,R=2,
                                 N=int(m*t),n=n,key=6184295700000000+i*1000000))
    return rows


def config(r):
    M,a=example(4,r['eps'])
    return spec(r,model=(M,a,a,1.,r['h'],None))
