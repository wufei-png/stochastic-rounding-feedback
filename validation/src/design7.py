from pathlib import Path
import numpy as np
import io, zipfile, urllib.request, xml.etree.ElementTree as ET
import json
from functools import lru_cache
from common import sha, objective, write
from itertools import product

frozen=Path('validation/frozen')
base=Path('runs/validation')
uci={
    'power':('294/combined+cycle+power+plant','CCPP/Folds5x2_pp.xlsx','cc7b2a4977c0a44e8221c91d9a7e5746b3c68186cff7e5c61c70af6432b98c7a',9568,4),
    'estate':('477/real+estate+valuation+data+set','Real estate valuation data set.xlsx','aa437bdac3ca23200258a0a58d251c0af90651aeaf7c7a07aaa714f0f9f25e2c',414,6),
    'red':('186/wine+quality','winequality-red.csv','3ed56667f4b828242bd732d7d1dd7f2861e54432239d7fa63877014cbb0304d4',1599,11)}
links={'wide':.5,'middle':.125,'narrow':1/128,'fork':.25}

def jobs():
    design=[(name,1.,n,r) for name in links for n,r in [(64,2),(1024,2),(4096,2),(1024,4)]]
    design.extend(product(uci,(.25,.5),(32,128,512),(2,)))
    return [dict(id=i,task=t,g=g,N=N,R=R,h=(1 if t in links else 2)/N,
                 n=32768 if t in links else 65536,key=7194100000000000+i*10**6) for i,(t,g,N,R) in enumerate(design)]

def load(t):
    name,member,checksum,n,d=uci[t]
    p=Path('data/raw/v7-'+name[:3]+'.zip')
    if not p.exists():
        p.parent.mkdir(exist_ok=True,parents=True)
        with urllib.request.urlopen('https://archive.ics.uci.edu/static/public/'+name+'.zip',timeout=60) as request:
            b=request.read()
        assert sha(b)==checksum
        p.write_bytes(b)
    assert sha(p.read_bytes())==checksum
    b=zipfile.ZipFile(p).read(member)
    if t=='red':
        z=np.loadtxt(io.BytesIO(b),delimiter=';',skiprows=1)
    else:
        sheet=zipfile.ZipFile(io.BytesIO(b)).read('xl/worksheets/sheet1.xml')
        rows=ET.fromstring(sheet).findall('.//{*}sheetData/{*}row')
        data=[]
        for i,row in enumerate(rows[1:],2):
            cells=[c for c in row.findall('{*}c') if c.find('{*}v') is not None]
            if not cells:continue
            assert all(c.attrib['r']==chr(65+j)+str(i) and c.get('t','n')=='n' for j,c in enumerate(cells))
            data.append([float(c.find('{*}v').text) for c in cells])
        z=np.asarray(data)
        if t=='estate':
            np.testing.assert_array_equal(z[:,0],np.arange(1,n+1))
            z=z[:,1:]
    assert z.shape==(n,d+1) and np.isfinite(z).all() and np.min(z.std(0))>0
    return z,dict(archive=checksum,member=sha(b),data=sha(z.astype('<f8').tobytes()),rows=n,d=d)

@lru_cache(None)
def prepared(t):
    if t in links:
        d=5 if t=='fork' else 3
        M=np.diag([1.125,1.125,1.,.75,1.25][:d])
        M[0,1]=M[1,0]=.125
        M[:2,2:]=[links[t],-.125,.375][:d-2]
        M[2:,:2]=M[:2,2:].T
        if d==5:
            M[2,3]=M[3,2]=.125
            M[3,4]=M[4,3]=-.125
        a=np.zeros(d); a[:2]=[.25,.625]
        x=a.copy(); x[:2]+=[.375,-.375]
        C=np.diag([0.,0.]+[1.]*(d-2))
        info={}
    else:
        z,info=load(t)
        M,r,_=objective((z-z.mean(0))/z.std(0))
        a=np.linalg.solve(M,r)
        x=np.zeros_like(a)
        C=M.copy()
        assert min(abs(r))>1e-9
    assert np.linalg.eigvalsh(M).min()>0
    return M,a,x,C,info

def prepare(out):
    out.mkdir(exist_ok=True,parents=True)
    obj={}
    for t in [*links,*uci]:
        M,a,x,C,info=prepared(t)
        obj[t]=dict(M=M.tolist(),a=a.tolist(),x=x.tolist(),C=C.tolist(),**info)
    (out/'problems.json').write_text(json.dumps(obj,indent=2)+'\n')
    write(out/'jobs.csv',jobs())

def problem(t):
    q=json.loads((frozen/'problems.json').read_text())[t]
    return [np.array(q[k]) for k in ('M','a','x','C')]

def config(r):
    M,a,x,C=problem(r['task'])
    return (' '.join(map(str,[len(a),r['n'],r['N'],r['R'],r['h'],r['key'],r['g'],*M.flat,*a,*x,*C.flat]))+'\n').encode()

if __name__=='__main__':
    prepare(frozen)
    for t in [*links,*uci]:
        M,a,x,C=problem(t)
        print(t,len(a),np.linalg.eigvalsh(M)[[0,-1]],M@(a-x))
