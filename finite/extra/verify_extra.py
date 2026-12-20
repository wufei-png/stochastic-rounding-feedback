"""Independent release checks for the exploratory tables and figures."""
import json
import sys
from pathlib import Path
import numpy as np
from common import read
from run import check_tables
from seal_finite import hashes

dest=Path('finite/exploratory')
record=dest/'receipt.json'


def release():
    names=list(dest.glob('*.csv'))+list(Path('finite/figures').glob('*.png'))
    names+=list(Path('finite/extra').glob('*.py'))+list(Path('finite/extra').glob('*.cpp'))
    names.append(Path('finite/extra.mk'))
    return dict(after='c9f16dd11c82bd117271de482457087c01f2c120',files=hashes(names))


def verify():
    assert json.loads(record.read_text())==release()
    counts=read(dest/'counts.csv')
    trans=read(dest/'transmission.csv')
    var=read(dest/'variance.csv')
    assert len(counts)==len(trans)==len(var)==6
    def val(a,k):
        return float(a[k])
    def same(x,y):
        np.testing.assert_allclose(x,y,atol=5e-12,rtol=1e-10)
    for a,b,v in zip(counts,trans,var):
        assert a['tau']==b['tau']==v['tau'] and a['m']==b['m']==v['m']
        same(val(a,'observed_reuse'),sum(val(b,k) for k in ['state','reread','integrator']))
        same(val(a,'obs_minus_lead'),val(a,'shape')+val(a,'scale_term'))
        same(val(v,'change'),val(b,'full_change')-val(b,'check'))
        same(val(b,'full_change'),sum(val(b,k) for k in ['off_input','recurrence','negative_square','backflow']))
        same(val(b,'bracket'),val(b,'ref')+val(b,'linear')-val(b,'quad'))
        same(val(a,'obs_second'),val(b,'bracket')+val(b,'innovation'))
    assert len(read(dest/'regression.csv'))==10
    assert len(read(dest/'weak.csv'))==24
    assert len(read(dest/'small.csv'))==20
    for path in dest.glob('*.csv'):
        for r in read(path):
            for k in r:
                if k.endswith('_lo'):
                    assert float(r[k])<=float(r[k[:-3]])<=float(r[k[:-3]+'_hi'])
    for r in read(dest/'regression.csv'):
        same(val(r,'direct'),val(r,'leading')*(1+sum(float(v) for k,v in r.items() if k.endswith('_pct'))/100))
    if '--compare' in sys.argv:
        check_tables(dest,Path('runs/finite-extra'))
    print('Exploratory fingerprints, paired moments and exact transmission splits verified.')


if __name__=='__main__':
    if '--seal' in sys.argv:
        assert not record.exists()
        record.write_text(json.dumps(release(),indent=2)+'\n')
    verify()
