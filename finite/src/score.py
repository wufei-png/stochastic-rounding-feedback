"""Score the full precommitted schedule. Unit is loss / h."""
import json
from pathlib import Path
import numpy as np
from common import read,write,put,ci,sha
from history import pieces,diff,stats
from plan import jobs,config,FROZEN,BASE
from sanity import replay


def band(lo,hi,center,radius):
    if lo>=center-radius and hi<=center+radius:
        return 'inside'
    if hi<center-radius or lo>center+radius:
        return 'outside'
    return 'unresolved'


def gain(x,main,other):
    return abs(x-other)-abs(x-main)


def compare(row,x,p,c,pad=0):
    mu,lo,hi=x
    row.update(value=mu,lo=lo,hi=hi,forecast=p,baseline=c,
               residual=mu-p,AE=abs(mu-p),AE_base=abs(mu-c),
               gain=gain(mu,p,c),gain_lo=min(gain(lo,p,c),gain(hi,p,c))-pad,
               gain_hi=max(gain(lo,p,c),gain(hi,p,c))+pad)


def raw(r):
    f=BASE/'raw'/('%02d.f64'%r['id'])
    receipt=json.loads(f.with_suffix('.json').read_text())
    assert receipt['sha']==sha(f.read_bytes()) and receipt['spec']==sha(config(r).encode())
    a=np.fromfile(f,dtype='<f8').reshape(r['n'],36)
    assert np.isfinite(a).all()
    return a


def split(a,r):
    if not r['eps']:
        assert np.all(a[:,[7,19,26,29]]==0)
    def arm(j,k,i):
        return pieces(a[:,j:j+4],a[:,k:k+4],a[:,i:i+3],r['eps'],r['h'])
    f=arm(0,4,24)
    b=arm(12,16,24)
    off=arm(8,4,27)
    boff=arm(20,16,27)
    return dict(fresh=f,off=off,block=b,block_off=boff,channel=diff(f,off),
                channel_block=diff(b,boff),reuse=diff(b,f),reuse_off=diff(boff,off),
                interaction=diff(diff(b,f),diff(boff,off)))


def analyze(dest):
    tables,accts,scores,audit=[],[],[],[]
    counts=[]
    for r,row in zip(jobs(),read(FROZEN/'predictions.csv'),strict=True):
        p={k:float(v) for k,v in row.items() if v}
        assert r['id']==p['id'] and r['eps']==p['eps'] and r['m']==p['m'] and r['tau']==p['tau']
        info={k:r[k] for k in ('id','tau','eps','m','n')}
        a=raw(r)
        audit.append(replay(r,a[0]))
        arms=split(a,r)
        for label,z in arms.items():
            np.testing.assert_allclose(z['Xi'],z['D23']+z['D4']+z['poly']+z['tail'],atol=5e-12)
            tables.append(stats(dict(**info,arm=label),z))
        for arm,start,channel in [('fresh','off','channel'),('block','block_off','channel_block')]:
            z=arms[arm]
            lead=p['lead']
            miss=z['Xi']-lead
            change=arms[channel]['D4']
            rest=miss-z['D23']-change
            np.testing.assert_allclose(rest,arms[start]['D4']-lead+z['poly']+z['tail'],atol=5e-12)
            t=stats(dict(**info,arm=arm,lead=lead),dict(miss=miss,D23=z['D23'],change=change,
                       off_excess=arms[start]['D4']-lead,remaining=rest,total_shift=arms[channel]['Xi']))
            for name,v in [('share23',z['D23']),('share_change',change),('share_both',change+z['D23'])]:
                ratio=v.mean()/miss.mean()
                put(t,name,ratio+ci((v-ratio*miss)/miss.mean()))
            accts.append(t)
        n=r['N']
        counts.append(stats(info,dict(fires=a[:,30],no_fire=(a[:,30]==0)*1.,
                    small=a[:,31]/n,small_block=a[:,32]/n,first=a[:,33],second=a[:,34],
                    double=a[:,35],single_first=a[:,33]-a[:,35],zero4=(a[:,3]==0)*1.)))
        def record(target,v,main,base,family,rel=None,pad=0):
            s=dict(**info,target=target,model=main,control=base,family=family)
            point=ci(v,family)
            compare(s,point,p[main],p[base],pad)
            radius=point[2]-point[0]
            s.update(radius=radius,numerical=pad,
                     band=band(point[1]-pad,point[2]+pad,p[main],rel*abs(p[main])) if rel else '',
                     planned_precision='',gain_lo_old='',gain_hi_old='')
            scores.append(s)
            return s
        f=arms['fresh']
        for k in ('cal_U','U','cal_intercept','cal_finest','cal_add','cal_B'):
            if k not in p:
                continue
            s=record('D23',f['D23'],'B',k,6 if not r['eps'] else 4,.05)
            if k=='cal_U':
                s['planned_precision']=int(s['radius']<=.0012 and 2*s['radius']<abs(p['B']-p[k]))
                s['gain_lo_old']=s['gain_lo']-p['cal_U_radius']
                s['gain_hi_old']=s['gain_hi']+p['cal_U_radius']
        record('D23',f['D23'],'cal_B','cal_U',6 if not r['eps'] else 4)
        pad=p['lead_pad']+p['jump_pad']
        for k in ('cal_Xi','cal_parts','lead','variance_Xi'):
            record('Xi',f['Xi'],'Xi',k,10,.05,pad)
        record('blockXi',arms['block']['Xi'],'blockXi','Xi',10,.10,pad+p['shift_pad'])
        # Zero change and the small-jump limit are distinct competitors.
        p['none']=0.
        record('reuse23',arms['reuse']['D23'],'shift23','none',10,.20)
        record('reuse4',arms['reuse']['D4'],'shift4','none',10,.25,p['shift_pad'])
        record('delta4',arms['channel']['D4'],'delta4','none',10,.20,p['jump_pad'])
        if not r['eps']:
            record('delta4',arms['channel']['D4'],'delta4','L4',6,.20,p['jump_pad'])
            record('reuse4',arms['reuse']['D4'],'shift4','limit_shift4',6,.25,p['shift_pad'])
    summary=[]
    for e in [0.,.25]:
        for finest in (True,False):
            subset=[s for s in scores if s['eps']==e and (not finest or s['m']==65536)]
            keys=['target','model','control']
            for values in sorted({tuple(s[k] for k in keys) for s in subset}):
                group=[s for s in subset if tuple(s[k] for k in keys)==values]
                s=dict(eps=e,finest=int(finest),cells=len(group),**dict(zip(keys,values)))
                for k in ('AE','AE_base','gain','gain_lo','gain_hi','gain_lo_old','gain_hi_old'):
                    s[k]=np.mean([v[k] for v in group]) if group[0][k]!='' else ''
                for band_name in ('inside','outside','unresolved'):
                    s[band_name]=sum(v['band']==band_name for v in group)
                s['precision']=sum(v['planned_precision']==1 for v in group)
                summary.append(s)
    for name,z in dict(paired=tables,accounting=accts,events=counts,score=scores,summary=summary,audit=audit).items():
        write(dest/(name+'.csv'),z)


if __name__=='__main__':
    analyze(BASE/'tables')
