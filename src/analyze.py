"""Read complete endpoint batches only. No analysis is used in scheduling."""
from pathlib import Path
import sys
import json
import numpy as np
from common import ci,put,read,write,regression,risk
from design import schedule,parameters
from practice import compute


def sq(v):
    return (v*v).sum(-1)


def relative(s,t):
    a,b=s.mean(),t.mean()
    r=np.sqrt(a/b)
    return r+ci(.5*r*(s/a-t/b))


def reference(M,a,start,T,eta):
    return a+np.linalg.matrix_power(np.eye(len(a))-eta*M,T)@(start-a)


def raw(base,r):
    x=np.fromfile(base/"raw"/("%02d.f64"%r['id']),dtype="<f8").reshape(r['n'],-1)
    assert np.isfinite(x).all()
    return x


def legacy_yacht(base,job,coeff,quick):
    M,a,objective,_,_=regression("yacht")
    data=raw(base,job).reshape(job['n'],4,2,2,6)
    costs=risk(data,objective,.25)
    checks=read("inputs/yacht_check.csv")
    rows=[]
    for j,T in enumerate([1024,4096]):
        m=reference(M,a,np.zeros_like(a),T,1/512)
        A,B=costs[:,0,j].T
        for k,R in enumerate([1,16,32,64]):
            X,Y=costs[:,k,j].T
            x,y=data[:,k,j].transpose(1,0,2)
            f=coeff["yacht",T//512]*(R/512)**.75
            row=dict(T=T,R=R,prediction=f)
            put(row,"rms",ci(sq(x-y),8,rms=True))
            put(row,"relative",relative(sq(x-y),sq(x-m)))
            row['bias']=f/row['rms']-1
            for key,z in dict(XR=X,YR=Y,X1=A,Y1=B,XiR=X-Y,Xi1=A-B,
                              DX=X-A,DY=Y-B,Gamma=(X-A)-(Y-B)).items():
                put(row,key,ci(z,72,1e-9 if R>1 or key not in ['DX','DY','Gamma'] else 0.))
            if not quick:
                orig=checks[len(rows)]
                for key,val in orig.items():
                    np.testing.assert_allclose(row[key],float(val),atol=1e-11,rtol=0)
            rows.append(row)
    write(base/"tables/yacht.csv",rows)
    forecasts=read("inputs/yacht_forecasts.csv")
    margins=[]
    for target in ["Gamma","DX","DY"]:
        def get(model,r):
            d=next(v for v in forecasts if v['model']==model and v['target']==target
                   and int(v['R'])==r['R'] and int(v['T'])==r['T'])
            return float(d['prediction']),float(d['numerical'])
        for model in (['P','S','S0','E'] if target!='DY' else ['E']):
            for r in rows:
                if r['R']==1:
                    continue
                f,b=get(model,r)
                main,d=get('P' if target!='DY' else 'E',r)
                val,lo,hi=[r[target+suffix] for suffix in ('','_lo','_hi')]
                gain=lambda x: abs(f-x)-abs(main-x)
                diff=[gain(x) for x in [lo,hi]]
                margins.append(dict(T=r['T'],R=r['R'],target=target,model=model,estimate=val,
                                    prediction=f,AE=abs(f-val),AE_low=max(0.,lo-f-b,f-hi-b),
                                    AE_high=max(abs(lo-f),abs(hi-f))+b,gain=gain(val),
                                    gain_low=min(diff)-b-d,gain_high=max(diff)+b+d))
    write(base/"tables/yacht_scores.csv",margins)


def legacy_air(base,r):
    M,a,training,heldout,_=regression("airfoil")
    # Rows store X and Q(X, threshold scheduled for the next update).
    data=raw(base,r).reshape(r['n'],5,2,2,5)
    old=read("inputs/airfoil_forecasts.csv")
    rows=[]
    for j,T in enumerate([1024,4160]):
        for k,R in enumerate([64,256,512,10000],1):
            for label,obj in [('training',training),('heldout',heldout)]:
                def contrast(native):
                    return (risk(data[:,k,j,int(native)],obj,.25,not native)-
                            risk(data[:,0,j,int(native)],obj,.25,not native))
                n=ci(contrast(True),1024)
                e=ci(contrast(False),6 if label=='training' and R!=10000 else 1024)
                row=dict(T=T,R=R,eval=label,native=n[0],radN=n[2]-n[0],export=e[0],radE=e[2]-e[0],
                         prediction='',AE='',AE_low='',AE_high='')
                if R!=10000:
                    ref=next(v for v in old if int(v['T'])==T and int(v['R'])==R)
                    pred=float(ref[label])
                    ae=abs(e[0]-pred)
                    row.update(prediction=pred,AE=ae,AE_low=max(0.,ae-row['radE']),AE_high=ae+row['radE'])
                # Independent diagonal interpolation for one of the evaluations.
                x=data[:,k,j,0]
                l=np.floor(x*4)/4
                diag=l*l+(x-l)*(2*l+.25)
                C,b,c=obj
                alt=.5*(diag@C.diagonal()+((x@(C-np.diag(C.diagonal())))*x).sum(1))-x@b+c
                np.testing.assert_allclose(alt,risk(x,obj,.25),atol=3e-14,rtol=0)
                rows.append(row)
    write(base/"tables/airfoil.csv",rows)


def arms(base,r,d):
    z=raw(base,r)
    if r['task']=='family':
        assert z.shape[1]==30
        return np.stack([z[:,:8],z[:,11:19],z[:,19:27]],axis=1).reshape(len(z),3,2,4),z[:,8:11],z[:,27:]
    return z.reshape(len(z),-1,2,d),None,None


def distances(rows,task,N,x,y,h):
    # Sorting solves the equal-mass univariate empirical W2 exactly.
    n=len(x)//2
    def w(a,b):
        return np.sqrt(np.mean((np.sort(a,axis=0)-np.sort(b,axis=0))**2,axis=0))
    paired=w(x,y)
    half=w(x[:n],y[:n])
    null_x,null_y=w(x[:n],x[n:]),w(y[:n],y[n:])
    for j in range(x.shape[1]):
        rows.append(dict(task=task,N=N,axis=j+1,h=h,empirical=paired[j],
                         scaled=paired[j]/h**.75,paired_half=half[j],null_X=null_x[j],null_Y=null_y[j],
                         sync=np.sqrt(np.mean((x[:,j]-y[:,j])**2))))


def geometry(row,axes,job,x,y,h,xi,forecast):
    task=job['task']
    scale=h**.75
    pro=np.zeros(len(x))
    axis=np.zeros(len(x))
    if x.shape[1]>=3:
        assert np.max(abs(y[:,1]-y[:,2]))<1e-12
        pro=(x[:,1]-x[:,2])/np.sqrt(2)
    if x.shape[1]==4:
        assert np.max(abs(y[:,3]))<1e-12
        axis=x[:,3]
    for key,z in dict(normal=pro**2+axis**2,axis4=axis**2,difference=pro**2,sync=sq(x-y)).items():
        put(row,key,ci(z,rms=True)/scale)
    put(row,'risk',ci(xi)/scale)
    row.update(pred_sync=float(forecast['rms'])/scale,pred_normal=float(forecast["normal"])/scale,
               pred_risk=float(forecast["xi"])/scale)
    distances(axes,task,row['N'],x,y,h)


def mesh_record(job,z,loss,model,forecast,axes):
    M,a,x0,g,h,_=model
    N,R=job["N"],job["R"]
    row=dict(task=job["task"],N=N,h=h,n=len(z),prediction=float(forecast['rms']))
    for i,tag in enumerate(['large','block','fine']):
        x,y=z[:,i].transpose(1,0,2)
        s=h/R if i else h
        m=reference(M,a,x0,N if not i else N*R,s)
        put(row,tag,ci(sq(x-y),1 if i else 5,rms=True))
        put(row,tag+'_rel',relative(sq(x-y),sq(x-m)))
        put(row,tag+'_fluct',ci(sq(x-m),rms=True))
        put(row,tag+'_Xi',ci(loss[:,i,0]-loss[:,i,1]))
        for j,label in enumerate(('X','Y')):
            row[tag+'_'+label]=loss[:,i,j].mean()
        row[tag+'_scaled']=row[tag]/(h/R if i==2 else h)**.75
        row[tag+'_scaled_Xi']=row[tag+'_Xi']/(h/R if i==2 else h)**.75
    p=row['prediction']
    put(row,'bias',p/np.array([row['large'],row['large_hi'],row['large_lo']])-1)
    row['decision']=band(row['bias_lo'],row['bias_hi'],0,.05)
    diff=loss[:,1]-loss[:,2]
    for i,label in enumerate(('X','Y')):
        put(row,'D'+label,ci(diff[:,i]))
        put(row,'same_h_'+label,ci(sq(z[:,0,i]-z[:,1,i]),rms=True))
    put(row,'Gamma',ci(diff[:,0]-diff[:,1]))
    put(row,'same_h_Xi',ci((loss[:,1,0]-loss[:,1,1])-(loss[:,0,0]-loss[:,0,1])))
    distances(axes,job["task"],N,z[:,0,0],z[:,0,1],h)
    return row


def band(lo,hi,target,delta):
    if lo>=target-delta and hi<=target+delta:
        return "inside"
    return "outside" if hi<target-delta or lo>target+delta else "unresolved"


def baseline(mesh):
    estimates=[]
    for task in ("yacht_mesh","diabetes"):
        group=[r for r in mesh if r['task']==task]
        a=group[0]
        for r in group[1:]:
            q=r['N']/a['N']
            for anchor in ('theory','observed'):
                center=a['prediction'] if anchor=='theory' else a['large']
                left=a['prediction'] if anchor=='theory' else a['large_lo']
                right=a['prediction'] if anchor=='theory' else a['large_hi']
                for power in (.5,.75,1.):
                    def gain(v):
                        return abs(v*q**-power-1)-abs(v*q**-.75-1)
                    v=center/r['large']
                    l,u=left/r['large_hi'],right/r['large_lo']
                    diffs=[gain(x) for x in [l,u,q**power,q**.75] if l<=x<=u]
                    estimates.append(dict(task=task,N=r['N'],anchor=anchor,power=power,
                        predicted=center*q**-power,absolute_relative=abs(v*q**-power-1),
                        gain=gain(v),gain_low=min(diffs),gain_high=max(diffs)))
    return estimates


def family_record(job,z,loss,cb,cf,h,forecast,psi):
    # Xi_R and Xi_1,h share the large-step martingale, Xi_1,eta uses the fine one.
    scale=h**.75
    c=job["c"]
    row=dict(N=job["N"],n=len(z),h=h,c=c,epsilon=float(forecast["epsilon"]),
             xi_target=float(forecast['xi'])/scale,gamma_target=float(forecast['gamma'])/scale,
             reuse_target=float(forecast['reuse'])/np.sqrt(h))
    raw_xi=(loss[:,:,0]-loss[:,:,1])/scale
    adj=raw_xi-.5*np.stack([cb.sum(1),cb.sum(1),cf.sum(1)],axis=1)/scale
    fourth=.5*(abs(z[:,:,0,3])-abs(z[:,:,1,3]))/scale
    kink=fourth-.5*np.stack([cb[:,2],cb[:,2],cf[:,2]],axis=1)/scale
    for name,u in [('raw',raw_xi),('adj',adj),('kink',kink),('rest',adj-kink)]:
        for label,v in zip(('large','block','fine','gamma'),[u[:,0],u[:,1],u[:,2],u[:,1]-u[:,2]]):
            put(row,name+'_'+label,ci(v))
    for label in ('large','block','gamma','kink_large','kink_block'):
        key=('adj_'+label) if not label.startswith('kink') else label
        target=row['gamma_target' if label=='gamma' else 'xi_target']
        uncertainty=(1.96*float(psi['gamma_se'])+abs(float(psi['gamma_resolution'])) if label=='gamma' else
                     .5*(1.96*float(psi['se'])+abs(float(psi['resolution']))))
        row[label+'_bias']=row[key]-target
        row[label+'_decision']=band(row[key+'_lo']-uncertainty,row[key+'_hi']+uncertainty,target,.2*target)
    put(row,'block_minus_large',ci(adj[:,1]-adj[:,0]))
    for j,key in enumerate(['DX','DY']):
        put(row,key,ci((loss[:,1,j]-loss[:,2,j])/np.sqrt(h)))
    np.testing.assert_allclose(row['raw_gamma'],(row['DX']-row['DY'])/h**.25,atol=1e-11)
    return row


def analyze(base,quick):
    dest=base/'tables'
    compute(dest)
    version=base/'forecast'
    coeff={(r['task'],int(r['tau'])):float(r['sync']) for r in read(version/'coefficients.csv')}
    forecasts={int(r['id']):r for r in read(version/'predictions.csv')}
    curve={float(r['c']):r for r in read(version/'curve.csv')}
    jobs=schedule(quick)
    legacy_yacht(base,jobs[0],coeff,quick)
    legacy_air(base,jobs[1])
    mesh,axes,geom,family=[],[],[],[]
    for job in jobs[2:]:
        t,N=job['task'],job['N']
        f=forecasts[job['id']]
        model=parameters(job)
        M,a,x0,g,h,obj=model
        z,cb,cf=arms(base,job,len(a))
        loss=risk(z,obj,g)
        if t in ('diabetes','yacht_mesh'):
            mesh.append(mesh_record(job,z,loss,model,f,axes))
            continue
        if job['c']<=0:
            row=dict(task=t,N=N,h=h,n=len(z))
            xi=loss[:,0,0]-loss[:,0,1]
            if cb is not None:
                xi=xi-.5*cb.sum(1)
            geometry(row,axes,job,z[:,0,0],z[:,0,1],h,xi,f)
            geom.append(row)
        if t=='family':
            family.append(family_record(job,z,loss,cb,cf,h,f,curve[job['c']]))
    for name,rows in dict(mesh=mesh,axes=axes,geometry=geom,family=family,baselines=baseline(mesh)).items():
        write(dest/(name+'.csv'),rows)
    print("All scheduled tables generated",flush=True)


if __name__=='__main__':
    analyze(Path(sys.argv[1]),'--quick' in sys.argv)
