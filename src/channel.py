"""Exploratory selective read, same first draw of each formal pair."""
import json
from pathlib import Path
import subprocess
import time
import numpy as np
from common import sha,ci,put,write,read,risk
from analyze import arms
from design import spec,schedule,parameters


def run():
    base=Path("runs/formal")
    assert json.loads((base/'latest.json').read_text())['status']=='complete'
    dest=Path("runs/channel")
    dest.mkdir(parents=True,exist_ok=True)
    out=[]
    binary=Path("build/channel")
    for job in schedule():
        if job["task"]!="family" or job["N"] not in (4096,65536):
            continue
        name="channel-%02d"%job['id']
        print(name,flush=True)
        (dest/'stage').write_text(name+'\n')
        fp=dest/(name+'.f64')
        src=spec(job).encode()
        receipt=dest/(name+'.json')
        key=dict(config=sha(src),program=sha(binary.read_bytes()))
        if not (fp.exists() and receipt.exists() and
                json.loads(receipt.read_text())==dict(key,content=sha(fp.read_bytes()))):
            temp=dest/(name+'-'+str(time.time_ns())+'.part')
            subprocess.run(["/usr/bin/time","-v",binary,temp],input=src,check=True)
            if fp.exists():
                fp.rename(dest/(name+'-'+str(time.time_ns())+'.old'))
            temp.rename(fp)
            receipt.write_text(json.dumps(dict(key,content=sha(fp.read_bytes()))))
        a=np.fromfile(fp,dtype="<f8").reshape(job['n'],9)
        assert np.isfinite(a).all()
        z,cb,_=arms(base,job,4)
        x,y=z[:,0].transpose(1,0,2)
        np.testing.assert_array_equal(a[:,4:8],y)
        scale=job["N"]**.75/2
        full=(abs(x[:,3])-abs(y[:,3])-cb[:,2])*scale
        off=(abs(a[:,3])-abs(y[:,3])-a[:,8])*scale
        q=dict(N=job["N"],c=job["c"],n=job["n"])
        put(q,"full",ci(full))
        put(q,"off",ci(off))
        put(q,"change",ci(full-off))
        put(q,"raw_off",ci((abs(a[:,3])-abs(y[:,3]))*scale))
        obj=parameters(job)[-1]
        put(q,"total_off",ci((risk(a[:,:4],obj,1)-risk(y,obj,1))*2*scale))
        out.append(q)
    write(dest/'channel.csv',out)


if __name__=='__main__':
    run()
