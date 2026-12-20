"""Verify the aggregate release, or compare a completed replay with the release."""
import json
from pathlib import Path
import sys
import numpy as np
from common import sha,read
from run import check_tables
from design import schedule


def verify():
    base=Path('results')
    receipt=json.loads((base/'receipt.json').read_text())
    assert receipt['jobs']==len(schedule())==46 and receipt['status']=='complete'
    for name,digest in receipt['tables'].items():
        assert sha((base/name).read_bytes())==digest, name
    meta=json.loads(Path('frozen/manifest.json').read_text())
    for name,digest in meta['source'].items():
        assert sha(Path(name).read_bytes())==digest, name
    assert sha(Path('frozen/jobs.csv').read_bytes())==meta['schedule']
    assert len(read(base/'family.csv'))==24
    for f in ['mesh','yacht']:
        for r in read(base/(f+'.csv')):
            np.testing.assert_allclose(float(r['Gamma']),float(r['DX'])-float(r['DY']),atol=1e-14)
    for r in read(base/'family.csv'):
        np.testing.assert_allclose(float(r['adj_gamma']),float(r['adj_block'])-float(r['adj_fine']),atol=1e-14)
    for r in read(base/'exploratory/decomposition.csv'):
        np.testing.assert_allclose(float(r['raw']),sum(float(r[s]) for s in ['linear','kink','cross']),atol=1e-14)
    print("Release fingerprints and identities verified.")


if __name__=='__main__':
    verify()
    if '--compare' in sys.argv:
        run=Path('runs/formal')
        assert json.loads((run/"latest.json").read_text())["status"]=="complete"
        check_tables(run/'tables',Path('results'))
        assert set(json.loads(Path('results/receipt.json').read_text())["tables"])=={f.name for f in (run/'tables').glob("*.csv")}
        print("Replayed scheduled tables agree.")
