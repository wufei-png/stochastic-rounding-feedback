"""Aggregate verification. Does not access local trajectories unless --compare."""
import sys
import json
from pathlib import Path
import numpy as np
from common import read
from plan import BASE, FROZEN, jobs
from run import check_tables
from seal_finite import verify_lock, RESULT, hashes, FILES
from coefficient import evaluate


def verify():
    lock=verify_lock()
    receipt=json.loads((RESULT/'receipt.json').read_text())
    assert receipt['status']=='complete' and receipt['jobs']==len(jobs())==10
    assert receipt['lock']==lock and receipt['tables']==hashes(RESULT.glob('*.csv'))
    assert {f.stem for f in RESULT.glob('*.csv')}==set(FILES)
    paired=read(RESULT/'paired.csv')
    audit=read(RESULT/'audit.csv')
    assert len(paired)==90 and len(audit)==10
    for job in jobs():
        i=job['id']
        assert max(float(audit[i][k]) for k in ('state','score','counts'))<1e-10
        z={r['arm']:r for r in paired if int(r['id'])==i}
        for arm,a in z.items():
            np.testing.assert_allclose(float(a['Xi']),sum(float(a[k]) for k in ('D23','D4','poly','tail')),atol=2e-12)
            for k in ('D23','D4','Xi'):
                assert float(a[k+'_lo'])<=float(a[k])<=float(a[k+'_hi'])
        for k in ('Xi','D23','D4'):
            np.testing.assert_allclose(float(z['interaction'][k]),
                       float(z['channel_block'][k])-float(z['channel'][k]),atol=2e-12)
        pred=read(FROZEN/'predictions.csv')[i]
        coeff=evaluate(job['tau'],job['eps'],order=128)
        np.testing.assert_allclose(float(pred['B']),coeff[:2,0].sum()/2,atol=1e-12)
    for s in read(RESULT/'score.csv'):
        x,p,c=(float(s[k]) for k in ('value','forecast','baseline'))
        np.testing.assert_allclose(float(s['gain']),abs(x-c)-abs(x-p),atol=1e-14)
    print('Lock, schedule, forecasts, receipts, decomposition and score identities verified.')
    if '--compare' in sys.argv:
        state=json.loads((BASE/'latest.json').read_text())
        assert state['status']==state['stage']=='complete' and state['exit']==0
        check_tables(RESULT,BASE/'tables')
        print('Complete batch agrees with the signed tables.')


if __name__=='__main__':
    verify()
