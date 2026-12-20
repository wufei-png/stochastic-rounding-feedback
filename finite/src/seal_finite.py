"""Lock files and seal only complete release tables. Per-source files stay local."""
from pathlib import Path
import subprocess
import json
import shutil
import sys
from common import sha,read
from plan import ROOT,BASE,FROZEN,config,jobs

SOURCE='5a1d4b57c63a88984b366a1ab89ae29ff0fe201d'
LOCK=FROZEN/'manifest.json'
RESULT=ROOT/'results'
FILES=['paired','accounting','events','score','summary','audit']


def hashes(paths):
    return {str(f):sha(f.read_bytes()) for f in sorted(paths)}


def git(*args):
    return subprocess.check_output(['git',*args],text=True).strip()


def freeze():
    assert not LOCK.exists()
    files=list(FROZEN.glob('*.csv'))+list((ROOT/'src').glob('*.py'))+list((ROOT/'src').glob('*.cpp'))
    files+=list(map(Path,['src/sim.cpp','src/design.py','src/common.py','src/run.py','src/theory.py',
              'src/audit.py','src/check.py','uv.lock','Makefile','finite/Makefile','finite/PLAN.md',
              'finite/THEORY.md','finite/batch.sh','results/family.csv','results/exploratory/channel.csv','frozen/jobs.csv']))
    record=dict(base=SOURCE,files=hashes(files),jobs=[sha(config(r).encode()) for r in jobs()])
    LOCK.write_text(json.dumps(record,indent=2)+'\n')


def verify_lock():
    r=json.loads(LOCK.read_text())
    assert r['files']==hashes(map(Path,r['files']))
    assert r['jobs']==[sha(config(j).encode()) for j in jobs()]
    assert r['base']==SOURCE
    rev=git('log','-1','--format=%H','--',str(LOCK))
    assert rev and git('show',rev+':'+str(LOCK))==LOCK.read_text().strip()
    return rev


def seal():
    rev=verify_lock()
    status=json.loads((BASE/'latest.json').read_text())
    assert status['stage']==status['status']=='complete' and status['exit']==0
    assert len(read(BASE/'tables/audit.csv'))==len(jobs())
    RESULT.mkdir(exist_ok=False)
    for name in FILES:
        shutil.copyfile(BASE/'tables'/(name+'.csv'),RESULT/(name+'.csv'))
    receipt=dict(lock=rev,run=status['commit'],status='complete',jobs=len(jobs()),
                 threads=status['threads'],python=status['python'],elapsed_s=status['elapsed_s'],
                 cpu_s=status['cpu_finished_s'],tables=hashes(RESULT.glob('*.csv')))
    (RESULT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__=='__main__':
    {'freeze':freeze,'seal':seal,'check':verify_lock}[sys.argv[1]]()
