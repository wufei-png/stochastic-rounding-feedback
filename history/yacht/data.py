import numpy as np, zipfile, pathlib, os, io, json, hashlib
from pathlib import Path
eta=1/512
g=.25
Ts=(1024,4096)
Rs=(1,16,32,64)
def writefile(path,val):
    Path(path).write_text(json.dumps(val,default=lambda v:v.tolist(),allow_nan=False,indent=2)+'\n')
def prepare():
    with zipfile.ZipFile(Path(os.environ['IN'])/'yacht.zip') as archive:
        assert archive.namelist()==['yacht_hydrodynamics.data']
        raw=archive.read(archive.namelist()[0])
    dat=np.loadtxt(io.BytesIO(raw),dtype='f8')
    assert dat.shape[1]==7 and np.isfinite(dat).all()
    avg=dat.mean(0)
    std=dat.std(0,ddof=0)
    z=(dat-avg)/std
    X=z[:,:-1].copy()
    y=z[:,-1].copy()
    n,p=X.shape
    M=X.T@X/n+0.05*np.eye(p)
    c=X.T@y/n
    a=np.linalg.solve(M,c)
    opt=.5*((y-X@a)**2).mean()+.025*(a@a)
    assert np.allclose(M,M.T,atol=1e-15,rtol=0)
    assert np.linalg.eigvalsh(M).min()>0
    writefile('pre/data.json',dict(data_sha256=hashlib.sha256(raw).hexdigest(),rows=n,columns=7,
        raw_mean=avg,raw_std=std,mean=z.mean(0),sd=z.std(0),M=M,rhs=c,a=a,spectrum=np.linalg.eigvalsh(M),
        optimum=opt,eta=eta,g=g,T=Ts,R=Rs))
    np.savetxt('pre/model.txt',np.r_[M.ravel(),a,opt],fmt='%.17g')
    m=np.zeros((max(Ts)+1,p))
    for k in range(max(Ts)):
        m[k+1]=m[k]-eta*(M@(m[k]-a))
    np.save('pre/ref.npy',m)
    print(n,p,hashlib.sha256(raw).hexdigest(),M,c,a,opt,np.linalg.eigvalsh(M),m[list(Ts)],sep='\n')
def model():
    a=json.loads(Path('pre/data.json').read_text())
    return np.array(a['M']),np.array(a['a']),a['optimum'],np.load('pre/ref.npy')
if __name__=='__main__':
    prepare()
