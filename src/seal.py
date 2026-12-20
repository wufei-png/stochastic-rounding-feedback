"""Build the binned illustration and a compact receipt after the fixed batch succeeds."""
from pathlib import Path
import json
import sys
import subprocess
import platform
from importlib.metadata import version
import numpy as np
from common import sha,write
from design import schedule
from analyze import arms


def histogram(base):
    job=next(r for r in schedule() if r['task']=='three' and r['N']==4096)
    z=arms(base,job,3)[0][:,0,:,1:]*np.sqrt(job['N'])
    # Use an odd number of bins so zero is at a center. Retain both tails.
    edges=np.linspace(-.22,.22,66)
    hist=[]
    for k in [0,1]:
        x=np.clip(z[:,k,:],edges[0],edges[-1])
        counts=np.histogram2d(*x.T,bins=edges)[0]
        assert counts.sum()==len(x)
        hist.append(counts.astype(int))
    rows=[dict(left2=x,left3=y,X=hist[0][i,j],Y=hist[1][i,j])
          for i,x in enumerate(edges[:-1]) for j,y in enumerate(edges[:-1])]
    write(base/'tables/histogram.csv',rows)


if __name__=="__main__":
    base=Path('runs/formal')
    state=json.loads((base/'latest.json').read_text())
    assert state["status"]=="complete" and state["exit"]==0
    histogram(base)
    receipt=dict(generator=state['commit'],start_utc=state['start'],status=state['status'],
        elapsed_seconds=round(state['elapsed_s'],1),child_cpu_seconds=round(state['cpu_finished_s'],1),
        maxrss_KiB=state["maxrss_finished_KiB"],python=platform.python_version(),
        arch=platform.machine(),threads=state["threads"],compiler=subprocess.check_output(
            ["g++","-dumpfullversion"],text=True).strip(),packages={k:version(k) for k in
            ['numpy','scipy','matplotlib','scikit-learn']},jobs=len(schedule()),
        tables={f.name:sha(f.read_bytes()) for f in sorted((base/'tables').glob("*.csv"))})
    (base/'receipt.json').write_text(json.dumps(receipt,indent=2)+"\n")
