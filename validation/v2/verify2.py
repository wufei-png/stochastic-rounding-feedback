import second
import subprocess,sys,json
from pathlib import Path
from design7 import base,frozen,jobs
from common import read,sha
def verify():
    flags=['validation/v2/frozen','validation/v2/PLAN.md','validation/v2/second.py','validation/v2/moment.py','validation/v2/integrate2.py','validation/v2/local2.cpp','validation/v2/score2.py','validation/v2/chains2.cpp','validation/frozen','validation/DERIVATION.md','validation/PLAN.md','validation/src/design7.py','validation/src/local.cpp','validation/src/local.py','validation/src/forecast7.py','validation/src/combine.py','src','finite']
    subprocess.run(['git','diff','--exit-code','f7e3e3678c701e280e3cc08f15b2c1ae1f7f477a','--',*flags],check=True)
    for r,p in zip(jobs(),read(frozen/'predictions.csv'),strict=True):
        assert all(str(v)==p[k] for k,v in r.items())
    assert len(jobs())==27
if __name__=='__main__':
    verify()
    if sys.argv[-1]!='lock':
        out=Path('validation/v2/results')
        for f,h in json.loads((out/'receipt.json').read_text())['tables'].items():
            assert sha((out/f).read_bytes())==h
            if sys.argv[-1]=='compare':assert sha((base/'tables'/f).read_bytes())==h
    print('Verified',sys.argv[-1])
