"""Post-seal diagnostics of real regression endpoints. No new streams or fits."""
from pathlib import Path
import json
import numpy as np
from common import risk,ci,put,write
from design import parameters,schedule
from analyze import arms,reference,sq


def decompose(job,base):
    M,a,x0,g,h,obj=parameters(job)
    Z=arms(base,job,len(a))[0]
    N,R=job["N"],job["R"]
    D=M.diagonal()
    H=M-np.diag(D)
    for i,arm in enumerate(("large","block","fine")):
        X,Y=Z[:,i].transpose(1,0,2)
        m=reference(M,a,x0,N if not i else R*N,h if not i else h/R)
        j=np.floor(m/g)
        slope=H@m-obj[1]+D*g*(j+.5)

        def excess(w):
            # Exact departure of a diagonal interpolant from its tangent cell.
            k=np.floor(w/g)
            return D*g*(k-j)*(w-.5*g*(k+j+1))

        z=X-Y
        u,v=X-m,Y-m
        linear=z*slope
        cross=.5*(u*(u@H)-v*(v@H))
        kink=excess(X)-excess(Y)
        delta=risk(X,obj,g)-risk(Y,obj,g)
        smooth=risk(X,obj,g,False)-risk(Y,obj,g,False)
        np.testing.assert_allclose(delta,(linear+cross+kink).sum(1),atol=3e-14,rtol=0)
        row=dict(task=job['task'],N=N,arm=arm,h=h if i!=2 else h/R)
        # Fit one unit direction on one half only. Test on the disjoint second half.
        mid=len(z)//2
        direction=z[:mid].mean(0)
        direction/=np.linalg.norm(direction)
        put(row,'signed_projection',ci(z[mid:]@direction))
        row['lower_95']=max(0.,row['signed_projection_lo'])
        row['sync']=np.sqrt(sq(z).mean())
        for key,vec in dict(raw=delta,smooth=smooth,linear=linear.sum(1),cross=cross.sum(1),
                            kink=kink.sum(1),nonlinear=(cross+kink).sum(1),
                            export_adjustment=delta-smooth).items():
            put(row,key,ci(vec))
        # Fresh-step centering also holds for the pre-read smooth quadratic.
        for key,vec in dict(centered_export=(cross+kink).sum(1),
                            centered_smooth=smooth-z@(M@m-obj[1])).items():
            put(row,key,ci(vec) if i!=1 else ('','',''))
        detail=[]
        for l in range(len(a)):
            sub=dict(task=job['task'],N=N,arm=arm,axis=l+1,reference=m[l],
                     distance=abs(m[l]-np.round(m[l]/g)*g),slope=slope[l],
                     X_sd=np.std(X[:,l]),Y_sd=np.std(Y[:,l]),
                     X_out=np.mean(np.floor(X[:,l]/g)!=j[l]),Y_out=np.mean(np.floor(Y[:,l]/g)!=j[l]))
            for tag,vec in dict(kink=kink,linear=linear,cross=cross,shift=z).items():
                put(sub,tag,ci(vec[:,l]))
            detail.append(sub)
        yield row,detail


if __name__=='__main__':
    base=Path('runs/formal')
    assert json.loads((base/'latest.json').read_text())['status']=='complete'
    rows,parts=[],[]
    for job in schedule():
        if job['task'] in ('yacht_mesh','diabetes'):
            for r,p in decompose(job,base):
                rows.append(r)
                parts.extend(p)
    write(base/'exploration/decomposition.csv',rows)
    write(base/'exploration/coordinate.csv',parts)
