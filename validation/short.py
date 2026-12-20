"""Exact small example. Integrate both codes in a block on each coordinate."""
from fractions import Fraction as F
from itertools import product
from collections import defaultdict
a=(F(1,2),F(0),F(0),F(0))

def advance(x,q,h):
    b,c,d,e=q[0]-a[0],*q[1:]
    return tuple(u-h*v for u,v in zip(x,(b+(c+d)/4,c+(b+e)/4,d+(b-e)/4,e+(c-d)/4)))

def cells(x):
    for k in (int(x//1),int(x//1+1)):
        lo=max(F(0),x-k)
        hi=min(F(1),x-k+1)
        if hi>lo: yield F(k),lo,hi

def average(n,r,h,X):
    states={a:F(1)}
    for block in range(n):
        prob=defaultdict(F)
        for x,p in states.items():
            for c in product(*(cells(z) for z in (x if X else a))):
                q,l,u=zip(*c)
                v=q if X else [qi+xi-ai for qi,xi,ai in zip(q,x,a)]
                y=advance(x,v,h)
                if r==1:
                    prob[y]+=p*volume(l,u)
                    continue
                if not X:
                    prob[advance(y,[qi+yi-ai for qi,yi,ai in zip(q,y,a)],h)]+=p*volume(l,u)
                    continue
                for word in product(*(cells(z) for z in y)):
                    w,L,U=zip(*word)
                    weight=volume(map(max,l,L),map(min,u,U))
                    if weight:prob[advance(y,w,h)]+=p*weight
        states=prob
        assert sum(prob.values())==1
    def risk(x):
        b,c,d,e=x
        return (sum(z*z+(z%1)*(1-z%1) for z in x)-b+F(1,4))/2+((b-a[0])*(c+d)+e*(c-d))/4
    return sum(p*risk(z) for z,p in states.items())

def volume(l,u):
    p=F(1)
    for x,y in zip(l,u):
        if x>=y:return F(0)
        p*=y-x
    return p

for n in (1,2):
    eta=F(1,8*n)
    b,f,l=[[average(N,R,h,X) for X in (True,False)] for N,R,h in
           ((n,2,eta),(2*n,1,eta),(n,1,2*eta))]
    print('N',n,'block',b,'fine',f,'large',l)
    dx,dy=[i-j for i,j in zip(b,f)]
    for k,z in zip(('dX','dY','Gamma','B-L','L-F'),(dx,dy,dx-dy,b[0]-b[1]-l[0]+l[1],l[0]-l[1]-f[0]+f[1])):
        print(k,z,float(z))
