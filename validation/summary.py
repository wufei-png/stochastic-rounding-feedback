"""Secondary diagnostics on sealed aggregates. No model selection."""
from collections import Counter
from pathlib import Path
from common import read,write
import numpy as np
def show(where):
    root=Path('validation',where)
    outcomes=read(root/'results/outcomes.csv')
    score=read(root/'results/score.csv')
    pred=read(root/'frozen/predictions.csv')
    print(root, 'n',sum(int(p['n']) for p in pred),'max audit',
          np.max([list(map(float,list(a.values())[1:])) for a in read(root/'results/audit.csv')],0))
    print('controls')
    for k in ['large_cv','fine_cv','check']:
        print(k,[v['id'] for v in outcomes if v['target']==k and float(v['lo'])*float(v['hi'])>0])
    for cat in sorted(set(v['group'] for v in score)):
        print(cat)
        for tag in ['L','Gamma','same','rms']:
            for m in ('lead','y','closed') if tag=='rms' else ('limit','local','ind','hybrid','moment','zero'):
                rows=[v for v in score if v['group']==cat and v['target']==tag and v['model']==m]
                if not rows:continue
                if tag=='rms' and m=='lead':
                    for key in ['y_warn','closed_warn']:
                        print(key,Counter((a[key],a['band']) for a in rows))
                if tag=='L' and cat=='controlled' and m=='limit':
                    for key in ['warn','Nwarn']:
                        print(key,Counter((a[key],a['band']) for a in rows))
                aa=np.array([float(v['error']) for v in rows])
                ss=np.array([float(v['err3se']) for v in rows])
                print(tag,m,'MAE, max, mean 3se',np.round([aa.mean(),aa.max(),ss.mean()],8),
                      Counter(v['band'] for v in rows))
                if tag!='Gamma' or cat!='data':continue
                for k in ('small','large'):
                    def count(a):
                        return '?' if a[k]=='?' else 'ok' if a[k]==a[k+'_pred'] else 'miss'
                    print(k,Counter(count(a) for a in rows),'sensitive:',[a['id'] for a in rows if a[k+'_sensitive']=='1'])
        print('max coefficient discrepancies',max(float(p['check']) for p in pred))
    for p in pred:
        if p['task'] not in ['energy','abalone','auto','power','red','estate']:continue
        o={r['target']:r for r in outcomes if r['id']==p['id']}
        if p['N']!='32':continue
        print(p['id'],p['task'],p['g'],p['R'],'L same F Gamma dx dy',*(round(float(o[k]['value'])*1e6,1) for k in ['L','same','F','Gamma','dx','dy']))
    return
if __name__=='__main__':
    for where in ['','v2']:show(where)
