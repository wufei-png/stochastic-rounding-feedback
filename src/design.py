"""Fixed experiment schedule. No outcomes enter any cell or stream choice."""
import numpy as np
from common import regression

LEVELS = [32,128,512,2048,8192]
CONSTRUCT = [256,1024,4096,16384,65536]
C = [0,.125,.5,1,2,4]
ROOT = 202612200000000


def schedule(quick=False):
    def cell(task,N,R,n,c=-1):
        return dict(task=task,N=N,R=R,n=128 if quick else n,c=c)
    rows = [cell("yacht",4096,1,32768),cell("airfoil",4160,1,65536)]
    for name in ("yacht_mesh","diabetes"):
        rows.extend(cell(name,N,4,16384) for N in LEVELS)
    for N in CONSTRUCT:
        n = 32768 if N<65536 else 16384
        rows.extend(cell(t,N,1,n) for t in ("one","three"))
        rows.extend(cell("family",N,2,n,c) for c in C if c*N**(-.25)<=.25)
    for idx,r in enumerate(rows):
        r["id"]=idx
        r["key"]=[2026121907,20261219][idx] if idx<2 else ROOT+idx*1000000+(500000 if quick else 0)
    return rows if not quick else [r for r in rows if r["id"]<2 or r["N"] in (32,128,256)]


def example(d,eps=0.):
    assert abs(eps)<=.25
    M = np.array([[1,.25,.25,eps],[.25,1,0,.25],[.25,0,1,-.25],[eps,.25,-.25,1.]])[:d,:d]
    a = np.eye(d)[0]*.5
    return M,a


def parameters(r):
    name,N = r["task"],r["N"]
    if name in ("one","three","family"):
        M,a=example({"one":1,"three":3,"family":4}[name],max(0,r["c"])*N**(-.25))
        return M,a,a,1.,1./N,(M,M@a,.5*a@M@a)
    M,a,obj,_,_=regression(name.split("_")[0])
    return M,a,np.zeros_like(a),.25,(1/512 if name in ("yacht","airfoil") else 2/N),obj


def spec(r, given=None, model=None):
    M,a,x,g,h,_=parameters(r) if model is None else model
    fields = ["given" if given is not None else r["task"],len(a),r["n"],r["N"],r["R"],h,r["key"],g,
              *M.ravel(),*a,*x]
    if given is not None:
        fields.extend(np.ravel(given))
    return " ".join(map(str,fields))+"\n"
