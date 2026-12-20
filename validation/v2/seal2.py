"""Archive fingerprints and summary tables on first execution only."""
import second
from design7 import base,sha
from pathlib import Path
import json,shutil,subprocess
state=json.loads((base/'latest.json').read_text())
assert state['exit']==0 and state['stage']=='complete'
out=Path('validation/v2/results')
assert not out.exists()
shutil.copytree(base/'tables',out)
state.update(tables={p.name:sha(p.read_bytes()) for p in sorted(out.glob('*.csv'))},
             forecast=subprocess.check_output(['git','rev-parse','f7e3e3678c701e280e3cc08f15b2c1ae1f7f477a'],text=True).strip())
(out/'receipt.json').write_text(json.dumps(state,indent=2)+'\n')
