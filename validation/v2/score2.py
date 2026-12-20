"""Outcome and scoring tables for all 34 frozen jobs."""
import second
from pathlib import Path
import json
import numpy as np
from design7 import problem,config,jobs,frozen,base,links,write
from common import read,ci,risk,sha
from test2 import exact
from itertools import product

def collect():
    audits=[];stats=[];receipts=[]
    for r in jobs():
        p=base/'raw'/('%02d.f64'%r['id'])
        info=json.loads(p.with_suffix('.json').read_text())
        assert info['spec']==sha(config(r)) and info['sha']==sha(p.read_bytes())
        receipts.append(dict(id=r['id'],**info))
        M,a,x,C=problem(r['task'])
        d=len(a)
        data=np.fromfile(p,'<f8').reshape(r['n'],6*d+3)
        assert np.isfinite(data).all()
        audits.append(exact(r,data[0]))
        n=16 if r['task'] in links else 27
        u=data[:,:-3].reshape(len(data),6,d)
        loss=risk(u,(C,C@a,0),r['g'])
        cl,cf,br=data[:,-3:].T
        mse=((u[:,0]-u[:,1])**2).sum(-1)
        L,P,F=(loss[:,::2]-loss[:,1::2]).T
        dx,dy=(loss[:,2:4]-loss[:,4:]).T
        vals=dict(rawL=L,rawP=P,rawF=F,rawGamma=P-F,large_cv=cl,fine_cv=cf,
                  L=L-cl,P=P-cl,F=F-cf,same=P-L,Gamma=(P-cl)-(F-cf),
                  change=(L-cl)-(F-cf),dx=dx,dy=dy,rms=mse,bracket=br,check=mse-br)
        np.testing.assert_allclose(vals['Gamma'],vals['same']+vals['change'],atol=1.e-13)
        np.testing.assert_allclose(dx-dy,vals['rawGamma'],atol=1.e-13)
        for k,z in vals.items():
            m,l,h=ci(z,family=n,rms=k in ('rms','bracket'))
            stats.append(dict(**r,target=k,value=m,lo=l,hi=h,sd_before_transform=z.std(ddof=1)))
    return stats,audits,receipts

def zone(v,tol):
    return 1 if v>tol else (-1 if v< -tol else 0)

def report(stats,preds):
    cells=[];detail=[];gains=[]
    for r in stats:
        k=r['target']
        if k not in ['L','P','F','same','Gamma','rms']:continue
        pr=preds[int(r['id'])]
        control=r['task'] in links
        cat='controlled' if control else 'data'
        f=lambda name:float(pr.get(k+'_'+name,0))
        z,l,u=[float(r[v]) for v in ('value','lo','hi')]
        scale=float(r['h']) if control else 1.
        models=['closed','lead','y'] if k=='rms' else ['local','ind','limit','zero']+(['cal','free'] if control else [])
        if k in ("Gamma","same"):models+=["hybrid","moment"]
        def loss(p,y):
            return abs(p/y-1) if k=='rms' else abs(p-y)/scale
        for name in models:
            p=f(name)
            se=f(name+'_se')
            row=dict(id=r['id'],task=r['task'],group=cat,N=r['N'],R=r['R'],g=r['g'],target=k,
                     value=z,lo=l,hi=u,model=name,pred=p,se=se,error=loss(p,z),
                     err3se=3*se/scale)
            tol=.05 if k=='rms' else .20
            a,b=(l*(1+tol),u*(1-tol))
            if k=='rms':
                band='in' if p>=b and p<=a else ('out' if p>u*(1+tol) or p<l*(1-tol) else '?')
            else:
                low=p-tol*abs(p);high=p+tol*abs(p)
                band='in' if l>=low and u<=high else ('out' if l>high or u<low else '?')
            for eps,s in [(.0001,'small'),(.001,'large')]:
                truth=zone(l,eps) if zone(l,eps)==zone(u,eps) else '?'
                row[s]=truth;row[s+'_pred']=zone(p,eps)
                row[s+'_sensitive']=int(zone(p-3*se,eps)!=zone(p+3*se,eps))
            cells.append(dict(**row,band=band,chi=pr['chi'],warn=pr['warn'],Nwarn=pr['Nwarn'],
                              y_warn=pr['rms_y_warn'],closed_warn=pr['rms_closed_warn']))
        for method in (['closed','lead'] if k=='rms' else (['limit','local'] if control else (["local","hybrid"] if k in ("Gamma","same") else ["local"]))):
            for other in models:
                if method==other:continue
                p,q=f(method),f(other)
                cand=[l,u]+[w for w in (p,q) if l<w<u]
                dif=[loss(q,y)-loss(p,y) for y in cand]
                detail.append(dict(id=r['id'],task=r['task'],group=cat,target=k,
                    flagged=int(pr['warn']),method=method,other=other,mae=loss(p,z),base=loss(q,z),
                    gain=loss(q,z)-loss(p,z),lower=min(dif),upper=max(dif),
                    sensitivity=min(dif)-3*(f(method+'_se')+f(other+'_se'))/scale))
    for g in sorted(set((v['group'],v['target'],v['method'],v['other']) for v in detail)):
        for flag in (['all',0,1] if g[0]=='controlled' else ['all']):
            w=[v for v in detail if (v['group'],v['target'],v['method'],v['other'])==g and
               (flag=='all' or v['flagged']==flag)]
            av={k:np.mean([v[k] for v in w]) for k in ('mae','base','gain','lower','upper','sensitivity')}
            gains.append(dict(zip(['group','target','method','other'],g),flagged=flag,n=len(w),**av,
                pass_rule=int(av['mae']<=.90*av['base'] and av['lower']>0)))
    return cells,detail,gains

if __name__=='__main__':
    stats,audits,receipts=collect()
    cells,detail,gains=report(stats,read(frozen/'predictions.csv'))
    for name,v in zip(['outcomes','audit','raw','score','differences','summary'],[stats,audits,receipts,cells,detail,gains]):
        write(base/'tables'/(name+'.csv'),v)
