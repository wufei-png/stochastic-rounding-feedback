"""Recompute only quantities identified by released aggregate inputs."""
from pathlib import Path
import numpy as np
from common import read, write


def compute(out):
    pilots = read("inputs/pilot.csv")
    rows = []
    for i in "12":
        p = {r["mode"]:r for r in pilots if r["pilot"] == i}
        for mode, r in p.items():
            a,h,y,g,j = [float(r[f]) for f in ("PA","PH","Y","guardX","guardY")]
            x = a-h
            if mode == "bm-fp":
                for k in ("PA","PH","Y","equal_question","equal_answer"):
                    np.testing.assert_allclose(float(r[k]),float(p["bm"][k])-float(p["fp"][k]),atol=2e-12)
                verdict = "above" if y-j > .1 else "unresolved"
            else:
                verdict = ("pass" if abs(x)+g < .25 and y-j > .50 else
                           "fail" if abs(x)-g >= .25 or y+j <= .50 else "unresolved")
            rows.append(dict(pilot=i,mode=mode,saving=x,s_min=x-g,s_max=x+g,
                             direct=y,y_min=y-j,y_max=y+j,nat=y*.0002,criterion=verdict))
    write(out/"precision.csv",rows)

    steps = read("inputs/steps.csv")
    result = []
    for r in steps:
        a,h,up,down = [float(r[f]) for f in ("K_a_B","K_half_B","up","down")]
        np.testing.assert_allclose((h-a)/a,up-down,atol=1e-12)
        result.append(dict(step=r["step"],mode=r["mode"],saving=a-h,
                           relative_net=(h-a)/a,relative_absolute=up+down,
                           under_A=int(a<=1),under_H=int(h<=1)))
    write(out/"steps.csv",result)
    rows = read("inputs/multipliers.csv")
    write(out/"shape.csv",[dict(n=len(s),mode=key,geometric=np.exp(np.mean(np.log([float(r[key]) for r in s]))))
          for s,keys in [(rows,["predicted","HF_all"]),
                         ([r for r in rows if r["C_fp"]],["predicted","C_fp","A_fp","A_bm","vLLM"])]
          for key in keys])
    write(out/"writeback.csv",[dict(batch=r["batch"],**{k:100*float(v) for k,v in r.items()
                                 if k not in ("batch","n")}) for r in read("inputs/state.csv")])


if __name__ == "__main__":
    compute(Path("results"))
