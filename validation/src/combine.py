from design7 import base,jobs,write
from common import read
from pathlib import Path
def combine(folder):
    a,b=[read(folder/n) for n in ['deterministic.csv','local.csv']]
    assert len(a)==len(b)==len(jobs())
    rows=[]
    for i,(v,w) in enumerate(zip(a,b)):
        assert v['id']==w['id']==str(i)
        rows.append(dict(**(v|w),warn=int(float(v['chi'])>.5),Nwarn=int(float(v['N'])<1024),
            rms_y_warn=int(abs(float(v['rms_lead'])/float(v['rms_y'])-1)>.05),
            rms_closed_warn=int(abs(float(v['rms_lead'])/float(v['rms_closed'])-1)>.05)))
    write(folder/'predictions.csv',rows)
if __name__=='__main__':combine(base/'precalc')
