"""Freeze or regenerate all predictors without simulating rounding trajectories."""
from pathlib import Path
import sys
import numpy as np
from scipy.stats import t
from common import read, write
from plan import FROZEN, TAUS, jobs
from coefficient import evaluate, direct
from mixture import continuous, repeat


def lookup(folder,name,tau):
    return {k:float(v) for r in read(folder/(name+'.csv')) if float(r['tau'])==tau for k,v in r.items()}


def old(m,eps,arm='large',source='history'):
    return next({k:float(v) for k,v in r.items() if k!='arm'} for r in read(FROZEN/(source+'.csv'))
                if int(r['m'])==m and float(r['eps'])==eps and r.get('arm','large')==arm)


def predict(dest):
    rows=[]
    coeff=[]
    power=[]
    for tau in TAUS:
        for ep in (0.,.25):
            a=evaluate(tau,ep)
            if not ep:
                np.testing.assert_allclose(a[0,:2].sum(1),direct(tau,65536),atol=5e-8)
            for i,x in enumerate(a):
                coeff.append(dict(tau=tau,eps=ep,axis=i+2,conditional=x[0].sum(),independent=x[1].sum(),
                                  reuse=x[2].sum(),**{f'in{j+2}':v for j,v in enumerate(x[0,1:])}))
    for r in jobs():
        tau,m,e,n=r['tau'],r['m'],r['eps'],r['n']
        g=lookup(dest,'gaussian',tau)
        j=lookup(dest,'jumps',tau)
        rep=lookup(dest,'repeat',tau)
        z=evaluate(tau,e).sum(-1)
        z1=evaluate(1,e).sum(-1)
        b,u,d=z[:2].mean(0)
        b1,u1,d1=z1[:2].mean(0)
        anchor=old(m,e)
        scale=u/u1
        # Empirical intercept from a linear least-squares fit in sqrt(h).
        ms=[256,1024,4096,16384,65536]
        intercept=np.polyfit(np.array(ms,dtype=float)**(-.5),[old(l,0)['D23'] for l in ms],1)[1]
        o=anchor['D23']
        paired=old(65536,e)
        old_rad=t.isf(.025/6,anchor['n']-1)*anchor['D23_sd']/np.sqrt(anchor['n'])
        calibrated=o*scale
        row=dict(id=r['id'],tau=tau,eps=e,m=m,B=b,U=u,cal_U=calibrated,cal_U_radius=old_rad*scale,
                 cal_B=b/b1*o,cal_add=o+u-u1,cal_finest=paired['D23']*scale,
                 cal_intercept=intercept*scale if e==0 else '',shift23=d,block23=d+b)
        if e==0:
            key=f'jump{m}'
            lead=g['lead']*m**.25
            extra=j[key]
            shift=rep[str(m)]
            delta=extra
            off=lead
            variance=g['L4']
            D4=lead+extra
            cal4=lead+(anchor['D4']-lookup(dest,'gaussian',1.)['lead']*m**.25)*variance/lookup(dest,'gaussian',1.)['L4']
            # Same-h transfer of total excess, including the 4th-axis correction.
            strong=lead+(anchor['Xi']-lookup(dest,'gaussian',1.)['lead']*m**.25)*scale
            xrad=m**.25*(3*g['lead_se']+abs(g['diff_lead']))
            erad=3*j[key+'_se']+abs(j['diff_'+key])+abs(j[f'quad_diff{m}'])
            srad=3*rep[str(m)+'_se']+abs(rep['diff_'+str(m)])
            limit_shift=g['J4']
        else:
            lead=0.
            D4=z[2,0]*.5
            off=evaluate(tau,e,mute=True)[2,0].sum()*.5
            delta=D4-off
            variance=D4
            shift=z[2,2]*.5
            limit_shift=shift
            cal4=anchor['D4']*z[2,1]/z1[2,1]
            strong=anchor['Xi']*z[:,1].sum()/z1[:,1].sum()
            xrad=erad=srad=0.
        row.update(lead=lead,D4=D4,off4=off,delta4=delta,L4=variance,cal4=cal4,shift4=shift,
                   limit_shift4=limit_shift,Xi=b+D4,variance_Xi=b+lead+variance,
                   blockXi=b+D4+d+shift,cal_Xi=strong,cal_parts=cal4+calibrated,
                   lead_pad=xrad,jump_pad=erad,shift_pad=srad)
        rows.append(row)
        if e==0:
            # Planning only. Inflate the corresponding historical SD by 50%.
            expected=t.isf(.025/6,n-1)*1.5*anchor['D23_sd']/np.sqrt(n)
            gap=abs(b-calibrated)
            power.append(dict(id=r['id'],tau=tau,m=m,n=n,old_sd=anchor['D23_sd'],predicted_radius=expected,
                              gap=gap,half_gap=gap/2,radius_over_half_gap=2*expected/gap,
                              calibration_radius=old_rad*scale,midpoint=(b+calibrated)/2,
                              residual_budget=gap/2-expected,old_residual=o-b1))
    write(dest/'integrals.csv',coeff)
    write(dest/'predictions.csv',rows)
    write(dest/'resolution.csv',power)
    write(dest/'jobs.csv',jobs())


if __name__=='__main__':
    folder=Path(sys.argv[1])
    folder.mkdir(parents=True,exist_ok=True)
    if '--tables' not in sys.argv:
        continuous(folder)
        write(folder/'repeat.csv',[repeat(tau,32768,512,41909871+i) for i,tau in enumerate(TAUS)])
    predict(folder)
