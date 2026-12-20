"""Noninteractive local driver. Only completion receipts affect scheduling."""
import datetime as dt
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import subprocess
import sys
import threading
import time
import traceback

import numpy as np
from common import read,sha
from design import schedule,spec


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def save(fp,record):
    part=fp.with_suffix(".writing")
    part.write_text(json.dumps(record,indent=2)+"\n")
    part.replace(fp)


def check_tables(left,right):
    for f in left.glob("*.csv"):
        a,b=read(f),read(right/f.name)
        assert len(a)==len(b), f.name
        for i,(v,w) in enumerate(zip(a,b)):
            assert v.keys()==w.keys()
            for k,x in v.items():
                if x!=w[k]:
                    np.testing.assert_allclose(float(x),float(w[k]),rtol=2e-7,atol=2e-11,
                                               err_msg=f"{f.name} {i} {k}")


def batch(quick):
    base=Path("runs", "quick" if quick else "formal")
    raw=base/"raw"
    raw.mkdir(exist_ok=True,parents=True)
    log=base/("attempt-"+str(time.time_ns()))
    log.mkdir()
    code=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    state=dict(start=now(),commit=code,python=platform.python_version(),
               platform=platform.machine(),threads=os.environ.get('OMP_NUM_THREADS'),
               stage="starting",status="running",exit=None)
    start=time.monotonic()
    stop=threading.Event()

    def mark():
        usage=resource.getrusage(resource.RUSAGE_CHILDREN)
        snapshot=dict(state,heartbeat=now(),elapsed_s=time.monotonic()-start,
                      cpu_finished_s=usage.ru_utime+usage.ru_stime,maxrss_finished_KiB=usage.ru_maxrss)
        save(log/"status.json",snapshot)
        save(base/"latest.json",snapshot)

    def pulse():
        while not stop.wait(20):
            mark()

    def stage(label):
        state["stage"]=label
        print(now(),label,flush=True)

    def call(label,cmd,stdin=None):
        stage(label)
        with open(log/(label+".log"),"wb") as out:
            result=subprocess.run(["/usr/bin/time","-v",*cmd],input=stdin,stdout=out,stderr=subprocess.STDOUT)
        with open(log/"events.jsonl","a") as f:
            f.write(json.dumps(dict(at=now(),stage=label,exit=result.returncode))+"\n")
        result.check_returncode()

    mark()
    beat=threading.Thread(target=pulse,daemon=True)
    beat.start()
    flag=['--quick'] if quick else []
    try:
        call('test',["make","-B","test"])
        call('predict',[sys.executable,"src/theory.py",base/'forecast',*flag])
        frozen=Path("frozen")
        manifest=json.loads((frozen/"manifest.json").read_text())
        new=json.loads((base/"forecast/manifest.json").read_text())
        assert manifest["inputs"]==new["inputs"] and manifest["source"]==new["source"]
        if not quick:
            assert manifest==new
            check_tables(frozen,base/"forecast")
            for key in ["A_tau","direct_zero","B_mean_ode"]:
                np.testing.assert_allclose(json.loads((frozen/'constants.json').read_text())[key],
                    json.loads((base/'forecast/constants.json').read_text())[key],rtol=1e-7)
        binary=sha(Path("build/sim").read_bytes())
        for r in schedule(quick):
            name="%02d"%r["id"]
            source=spec(r).encode()
            stamp=dict(spec=sha(source),binary=binary)
            dest=raw/(name+'.f64')
            receipt=raw/(name+'.json')
            if dest.exists() and receipt.exists():
                if json.loads(receipt.read_text())==dict(stamp,sha=sha(dest.read_bytes())):
                    stage(name+"-verified")
                    continue
            for f in [dest,receipt]:
                if f.exists():
                    f.rename(log/("previous-"+f.name))
            temp=log/(name+".part")
            call(name+"-"+r["task"],["build/sim",temp],source)
            temp.rename(dest)
            save(receipt,dict(stamp,sha=sha(dest.read_bytes())))
        call('summarize',[sys.executable,"src/analyze.py",base,*flag])
        state.update(status="complete",exit=0)
        stage("complete")
    except BaseException as e:
        state.update(status="failed",exit=getattr(e,"returncode",1))
        (log/"failure.txt").write_text(traceback.format_exc())
        raise
    finally:
        stop.set()
        beat.join()
        mark()


if __name__=='__main__':
    batch("--quick" in sys.argv)
