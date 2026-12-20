"""Optional bounded provenance check. Never needed by public-data replay."""
from pathlib import Path
import sys
import numpy as np
from common import read, write, sha, regression, risk, ci


def select(rows, fields):
    return [{k:r[k] for k in fields.split()} for r in rows]


def reduce_old(root, out):
    # Keep no prompt, position, question identifier, weight, per-source value or raw fingerprint.
    p = read(root/'review-26D/recalculated.csv')
    audit = []
    for pilot in '12':
        for mode in ('fp','bm','vllm','bm-fp'):
            s = [r for r in p if (r['pilot'],r['mode']) == (pilot,mode)]
            row = select([r for r in s if r['stat']=='overall'], 'pilot mode PA PH Y guardX guardY')[0]
            for stat in ('equal_question','equal_answer'):
                row[stat] = next(r['Y'] for r in s if r['stat']==stat)
            drop = [float(r['Y']) for r in s if r['stat'].startswith('drop_')]
            assert len(drop)==16
            row.update(drop_min=min(drop),drop_max=max(drop))
            audit.append(row)
    write(out/'pilot.csv',audit)
    base = root/'review-2026-12-13'
    write(out/'steps.csv',select([r for r in read(base/'response.csv')
                                  if r['mode'] in ('A_fp','A_bm')], 'step mode K_a_B K_half_B up down'))
    write(out/'multipliers.csv',select(read(base/'multipliers.csv'),
                                      'step predicted HF_all C_fp A_fp A_bm vLLM'))
    write(out/'state.csv',select([r for r in read(root/'review-11A/state.csv') if r['arms']=='SPN'],
                                 'batch n visible_share_min visible_share_max state_share_min state_share_max changed_min changed_max'))
    y = root/'rounding-block-law/results'
    write(out/'yacht_forecasts.csv',select([r for r in read(y/'cell_score.csv')
          if r['model'] in ('P','S','S0','E')], 'T R target model prediction numerical'))
    air = root/'review-rounding-refresh'
    main = read(air/'main.csv')
    transfer = read(air/'transfer.csv')
    assert [(r['T'],r['R']) for r in main] == [(r['T'],r['R']) for r in transfer]
    write(out/'airfoil_forecasts.csv',[dict(T=m['T'],R=m['R'],training=m['pred'],heldout=v['pred'],
        sensitivity=m['sensitivity']) for m,v in zip(main,transfer)])


def yacht(root, dest):
    y = root/'rounding-block-law/results'
    assert sha((y/'ci.csv').read_bytes())=='18fab6c09a3ef65975c3855ec9575bc4b7e1a350bdef4bbbde2560441f9088a1'
    M,a,obj,_,_ = regression('yacht')
    w = np.memmap(y/'raw.f64',dtype='<f8',mode='r',shape=(32768,2,4,2,7))
    r = risk(w[...,:6],obj,.25)
    err = np.max(np.abs(r-w[...,6]))
    assert err < 1e-12
    saved = {(int(v['T']),int(v['R']),v['target']):[float(v[f]) for f in ('mean','lo','hi')]
             for v in read(y/'ci.csv')}
    rows = []
    for j,T in enumerate((1024,4096)):
        for k,R in enumerate((1,16,32,64)):
            X,Y = r[:,j,k].T
            A,B = r[:,j,0].T
            rr = dict(T=T,R=R)
            for name, z in dict(XR=X,YR=Y,X1=A,Y1=B,XiR=X-Y,Xi1=A-B,DX=X-A,DY=Y-B,Gamma=(X-A)-(Y-B)).items():
                v = ci(z,72,1e-9)
                if R>1:
                    np.testing.assert_allclose(saved[T,R,name],v,rtol=0,atol=1e-12)
                rr[name] = v[0]
            rr['rms'] = np.sqrt(np.mean(((w[:,j,k,0,:6]-w[:,j,k,1,:6])**2).sum(-1)))
            rows.append(rr)
    print("Rebuilt",r.size,"Yacht risks. Max saved loss error",err,"and 54 intervals matched.")
    write(dest/'yacht_check.csv',rows)


def air_check(root, results):
    old = root/'review-rounding-refresh'
    fixed = read(old/'fixed.csv')
    for r in read(results/'airfoil.csv'):
        T,R = r['T'],r['R']
        train = r['eval']=='training'
        if R == '10000':
            b = next(s for s in fixed if s['T']==T and s['eval']==r['eval'])
            xs = [b[k] for k in ('native','radN','export','radE')]
            ys = [r[k] for k in ('native','radN','export','radE')]
        else:
            f = 'main' if train else 'transfer'
            b = next(s for s in read(old/(f+'.csv')) if s['T']==T and s['R']==R)
            xs = [b['est'], float(b['high'])-float(b['est']) if train else b['rad']]
            ys = [r['export'],r['radE']]
        np.testing.assert_allclose(np.array(xs,float),np.array(ys,float),atol=1e-11,rtol=0)
    print("Matched Airfoil intervals including native and export for fixed thresholds.")


if __name__=='__main__':
    root, dest = map(Path,sys.argv[1:3])
    if len(sys.argv)==4:
        air_check(root,Path(sys.argv[3]))
    else:
        reduce_old(root,dest)
        yacht(root,dest)
