"""Development evidence only. Rebuild paired estimates from the original local files."""
import json
from pathlib import Path
import numpy as np
from common import read, write, ci, put, sha
from design import example, schedule, spec


def pieces(x,y,cv,eps,h):
    """Pathwise telescoping decomposition of the exported loss, all in h units."""
    M,a=example(4,eps)
    def exported(v):
        q=v-a
        r=v%1
        return ((q*(q@M)).sum(1)+(r*(1-r)).sum(1))*.5
    def cross(v):
        q=v-a
        return ((q@ (M-np.eye(4)))*q).sum(1)*.5
    raw=(exported(x)-exported(y))/h
    q=(cross(x)-cross(y))/h
    z=.5*(abs(x[:,1:])-abs(y[:,1:]))/h
    tail=raw-z.sum(1)-q
    k=z-.5*cv/h
    return dict(raw23=z[:,:2].sum(1),raw4=z[:,2],raw=raw,D2=k[:,0],D3=k[:,1],
                D23=k[:,:2].sum(1),D4=k[:,2],poly=q,tail=tail,Xi=raw-.5*cv.sum(1)/h)


def diff(a,b):
    return {k:a[k]-b[k] for k in a}


def stats(info,vec):
    row=info.copy()
    for k,v in vec.items():
        put(row,k,ci(v))
        row[k+'_sd']=v.std(ddof=1)
    return row


def historical(dest):
    rows=[]
    interventions=[]
    table=read('results/family.csv')
    audit=[]
    for job in schedule():
        N,c,n=job['N'],job['c'],job['n']
        if job['task']!='family':
            continue
        def checked(folder,name,width,raw=True):
            f=Path(folder,name+'.f64')
            stamp=json.loads(f.with_suffix('.json').read_text())
            assert stamp['spec' if raw else 'config']==sha(spec(job).encode())
            assert stamp['sha' if raw else 'content']==sha(f.read_bytes())
            a=np.fromfile(f,dtype='<f8').reshape(n,width)
            assert np.isfinite(a).all()
            return a
        h=1/N
        eps=c*h**.25
        a=checked('runs/formal/raw','%02d'%job['id'],30)
        r=table[len(audit)]
        assert float(r['c'])==c and int(r['N'])==N
        info=dict(m=N,c=c,eps=eps,n=n)
        base=dict(large=pieces(a[:,:4],a[:,4:8],a[:,8:11],eps,h),
                  block=pieces(a[:,11:15],a[:,15:19],a[:,8:11],eps,h),
                  fine=pieces(a[:,19:23],a[:,23:27],a[:,27:30],eps,h))
        base['gamma']=diff(base['block'],base['fine'])
        base['reuse']=diff(base['block'],base['large'])
        maxdiff=0.
        for arm,z in base.items():
            if arm!='reuse':
                for key,prefix in [('Xi','adj'),('raw','raw'),('D4','kink')]:
                    maxdiff=max(maxdiff,abs(z[key].mean()*h**.25-float(r[prefix+'_'+arm])))
            target=float(r['xi_target'])*N**.25
            if arm=='gamma': target=float(r['gamma_target'])*N**.25
            if arm=='fine': target-=float(r['gamma_target'])*N**.25
            if arm=='reuse': target=0.
            gap=z['Xi']-target
            rows.append(stats(dict(**info,arm=arm,lead=target,fraction=z['D23'].mean()/gap.mean()),
                              dict(**z,miss=gap,beyond23=gap-z['D23'])))
        assert maxdiff<2e-12
        audit.append(dict(**info,maxdiff=maxdiff))
        if N not in (4096,65536):
            continue
        u=checked('runs/channel','channel-%02d'%job['id'],9,False)
        np.testing.assert_array_equal(u[:,4:8],a[:,4:8])
        # Only axis 4 has a separate control in this archive. Borrow 2 and 3.
        off=pieces(u[:,:4],u[:,4:8],np.c_[a[:,8:10],u[:,8]],eps,h)
        delta=diff(base['large'],off)
        full=base['large']
        lead=float(r['xi_target'])*N**.25
        unexplained=full['Xi']-lead-full['D23']-delta['D4']
        np.testing.assert_allclose(unexplained,off['D4']-lead+full['poly']+full['tail'],atol=1e-12)
        interventions.append(stats(dict(**info,lead=lead),dict(**delta,off4=off['D4'],off23=off['D23'],
                                off_total=off['Xi'],remaining=unexplained)))
    assert len(audit)==24 and len(interventions)==11
    write(dest/'history.csv',rows)
    write(dest/'switch.csv',interventions)
    write(dest/'history_check.csv',audit)


if __name__=='__main__':
    import sys
    historical(Path(sys.argv[1]))
