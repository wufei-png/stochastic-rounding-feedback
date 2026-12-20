"""Second independent schedule. Bind the frozen v1 interfaces to this design."""
import sys,io,json,zipfile,urllib.request,xml.etree.ElementTree as ET
from pathlib import Path
from itertools import product
import numpy as np
from common import objective,sha,write,read
import design7
from moment import gaussian
inputs={
'abalone':('1/abalone','abalone.data','755a6a67c5b266961a3f149ea13be2cfb6e6c727e48cee3c83bc0b4526210ee4',4177,7),
'auto':('9/auto+mpg','auto-mpg.data','5fc1507522b73b8050d3aa45df51eefe1b666ae5f428a5f1347b6483339f1003',392,7),
'energy':('242/energy+efficiency','ENB2012_data.xlsx','499441eee27929a4b00417f58fd8c63c9cc14b8a71520cd0dd27fcb626738351',768,8)}
folder=Path("validation/v2/frozen")
base=Path('runs/validation2')
def jobs():
    rows=[]
    for task in inputs:
        for g,n,r in [*product((.25,.5),(32,128),(2,4)),(.25,512,2)]:
            j=len(rows)
            rows.append(dict(id=j,task=task,g=g,N=n,R=r,h=2/n,n=65536,key=7344100000000000+10**6*j))
    return rows

def prepare(out):
    out.mkdir(exist_ok=True,parents=True)
    objs={}
    for task,(name,member,check,rows,d) in inputs.items():
        path=Path('data/raw/v7b-'+name.split('/')[0]+'.zip')
        if not path.exists():
            path.parent.mkdir(exist_ok=True,parents=True)
            with urllib.request.urlopen('https://archive.ics.uci.edu/static/public/'+name+'.zip') as response:
                data=response.read()
            assert sha(data)==check
            path.write_bytes(data)
        assert sha(path.read_bytes())==check
        body=zipfile.ZipFile(path).read(member)
        if task=='abalone':z=np.loadtxt(io.BytesIO(body),usecols=range(1,9),delimiter=',')
        if task=='auto':
            v=[line.split()[:8] for line in body.decode().splitlines()]
            assert len(v)==398 and sum('?' in q for q in v)==6
            z=np.array([q[1:]+q[:1] for q in v if '?' not in q],dtype=float)
        if task=='energy':
            doc=zipfile.ZipFile(io.BytesIO(body)).read('xl/worksheets/sheet1.xml')
            v=[]
            for i,r in enumerate(ET.fromstring(doc).findall('.//{*}sheetData/{*}row')[1:],2):
                cells=[c for c in r.findall('{*}c') if c.find('{*}v') is not None]
                if cells:
                    assert len(cells)==10 and all(c.attrib['r']==chr(65+j)+str(i) and c.get('t','n')=='n' for j,c in enumerate(cells))
                    v.append([float(c.find('{*}v').text) for c in cells[:9]])
            z=np.asarray(v)
        assert z.shape==(rows,d+1) and np.isfinite(z).all() and min(z.std(0))>0
        M,b,_=objective((z-z.mean(0))/z.std(0))
        assert min(abs(b))>1e-10
        objs[task]=dict(archive=check,member=sha(body),rows=rows,d=d,data=sha(z.astype('<f8').tobytes()),
              M=M.tolist(),a=np.linalg.solve(M,b).tolist(),x=np.zeros(d).tolist(),C=M.tolist())
        print(task,rows,d,np.linalg.eigvalsh(M)[[0,-1]],min(abs(b)))
    (out/'problems.json').write_text(json.dumps(objs,indent=2)+'\n')
    write(out/'jobs.csv',jobs())

design7.base=base
design7.frozen=folder
design7.jobs=jobs
if __name__=='__main__':
    tmp=base/'precalc'
    tmp.mkdir(parents=True,exist_ok=True)
    mode=sys.argv[1]
    if mode=='prepare':prepare(tmp)
    if mode=='forecast':
        from forecast7 import calculate
        from integrate2 import estimate
        rows=[]
        for r in jobs():
            d=calculate(r)
            p=estimate(r)
            rows.append(d|p)
            write(tmp/'forward.csv',rows)
            print(r['id'],r['task'],p['Gamma_local'],p['Gamma_local_se'],flush=True)
    if mode=='moment':
        rows=[]
        for r in jobs():
            same,full,c=gaussian(r,design7.problem(r['task']),417250+r['id'],16,1024)
            v=dict(id=r['id'],same_moment=same.mean(),same_moment_se=same.std(ddof=1)/4,
                 Gamma_moment=full.mean(),Gamma_moment_se=full.std(ddof=1)/4,clips=c)
            rows.append(v)
            write(tmp/'moments.csv',rows)
            print(r['id'],r['task'],v['Gamma_moment'],c,flush=True)
    if mode=='combine':
        rows=[]
        for r,p,v in zip(jobs(),read(tmp/'forward.csv'),read(tmp/'moments.csv'),strict=True):
            assert p['id']==v['id']==str(r['id'])
            z=p|v
            z.update(same_hybrid=v['same_moment'],same_hybrid_se=v['same_moment_se'],
               Gamma_hybrid=float(v['same_moment'])+float(p['L_local'])-float(p['F_local']),
               Gamma_hybrid_se=np.linalg.norm([float(z[k+'_se']) for k in ('same_moment','L_local','F_local')]))
            z.update(warn=0,Nwarn=0,rms_y_warn=int(abs(float(p['rms_lead'])/float(p['rms_y'])-1)>.05),
                     rms_closed_warn=int(abs(float(p['rms_lead'])/float(p['rms_closed'])-1)>.05))
            rows.append(z)
        write(tmp/'predictions.csv',rows)
