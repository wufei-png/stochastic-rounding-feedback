"""Adapted from src/run.py (5a1d4b5). Isolated paths, binary, receipts and schedule."""
import datetime as dt
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
import threading
import time
import traceback

from common import sha
from run import check_tables
from plan import BASE, FROZEN, jobs, config
from seal_finite import verify_lock


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def save(fp,record):
    part=fp.with_suffix(".writing")
    part.write_text(json.dumps(record,indent=2)+"\n")
    part.replace(fp)


def batch():
    base=BASE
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
    try:
        verify_lock()
        call('test',["make","-B","-f","finite/Makefile","paired-test"])
        call('predict',[sys.executable,"finite/src/forecast.py",base/'forecast'])
        check_tables(base/'forecast',FROZEN)
        binary=sha(Path("build/paired").read_bytes())
        for r in jobs():
            name="%02d"%r["id"]
            source=config(r).encode()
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
            call(name+"-"+r["task"],["build/paired",temp],source)
            temp.rename(dest)
            save(receipt,dict(stamp,sha=sha(dest.read_bytes())))
        call('summarize',[sys.executable,'finite/src/score.py'])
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
    batch()
