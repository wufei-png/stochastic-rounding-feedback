"""Numerical controls on deterministic quantities only."""
from response import *
from scipy.integrate import quad
from itertools import product
from math import erf,exp,sqrt,pi
import hashlib
dd=json.loads(Path('pre/details.json').read_text())
exo=json.loads(Path('pre/exo.json').read_text())
assert np.max(np.abs(m-(a-powA@a)))<5e-13
# Re-evaluate the initial normal equations in long double.
with zipfile.ZipFile(Path(os.environ['IN'])/'yacht.zip') as z:
    raw=z.read(z.namelist()[0])
table=np.loadtxt(io.BytesIO(raw),dtype=np.longdouble)
table=(table-table.mean(0))/table.std(0)
B=table[:,:6];y=table[:,6]
MM=B.T@B/len(B)+np.longdouble('0.05')*np.eye(6)
rhs=B.T@y/len(B)
lsres=float(abs(MM@a-rhs).max())
assert lsres<5e-13
m.astype('=f8').tofile('pre/m.bin')
# Check the clip formula directly with all 32 adjacent patterns at selected times.
maxclip=maxjump=0.
for k in (0,1,77,1023,2345,4095):
    x=m[k];l=g*np.floor(x/g)
    for j in range(p):
        jj=[t for t in range(p) if t!=j]
        frac=phase(x[jj])
        hz=0.;lk=0.
        for bits in product([0,1],repeat=p-1):
            q=l.copy();q[jj]+=g*np.array(bits)
            prob=np.prod(np.where(bits,frac,1-frac))
            d=-(M@(q-a))[j]
            hz+=prob*(max(0,d)+min(0,d-J[j]))
            lk+=prob*(max(0,d+J[j])+min(0,d))
        maxclip=max(maxclip,abs(hz+(M@(x-a))[j]-drift[j].base[k,0]))
        maxjump=max(maxjump,abs(hz-lk-drift[j].jump(0)[k,0]))
assert max(maxclip,maxjump)<1e-12
# Time point check on two univariate expectation identities via direct quadrature.
def cn(z):return .5*(1+erf(z/sqrt(2)))
def dn(z):return exp(-.5*z*z)/sqrt(2*pi)
eq1=eq2=0.
for entry in dd:
    T,R=entry['T'],entry['R']
    assert T%R==0
    t=R*eta
    for j in range(p):
        sx,sy=np.sqrt(t*S[T-1,j,j]),np.sqrt(t*S[T,j,j])
        r=t*(S[T-1]@A.T)[j,j]/(sx*sy)
        zx=(np.rint(m[T-1,j]/g)*g-m[T-1,j])/sx
        zy=(np.rint(m[T,j]/g)*g-m[T,j])/sy
        if abs(zx)<9 and abs(zy)<9:
            b=(zy/r) if r!=0 else 0.
            pts=[b] if zx<b<12 else []
            q=quad(lambda z:dn(z)*cn((r*z-zy)/sqrt(1-r*r)),zx,12,points=pts,epsabs=2e-14,epsrel=1e-12)[0]
            z=two_tail(np.array([zx]),zy,np.array([r]),roots_legendre(64))[0]+cn(-zx)*cn(-zy)
            eq1=max(eq1,abs(q-z))
        y=m[T,j]
        knots=[(g*i-y)/sy for i in range(-6,10) if abs(g*i-y)<12*sy]
        q=quad(lambda z:dn(z)*v(y+sy*z),-12,12,points=knots,epsabs=1e-14)[0]
        eq2=max(eq2,abs(q-gauss_v(y,sy)))
assert max(eq1,eq2)<1e-10
with open('pre/points.csv') as f:
    points=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
assert len(points)==6
check=dict(max_K_err=float(maxclip),max_jump_err=float(maxjump),max_bivariate_err=eq1,max_v_err=float(eq2),
           max_discrete_ref_err=abs(m-(a-powA@a)).max(),max_opt_residual80=lsres,
           max_quadrature_difference=max(row['quad_err'] for row in dd),
           max_two_phase_covariance_diff=max(row['errcov'] for row in exo),
           max_CF_diff=max(row['errcf'] for row in exo),
           max_truncation=max(row['trunc_bound'] for row in exo),
           MAE_gain_ceiling_vs_S=np.mean([abs(r['GammaP']-r['GammaS']) for r in points]),
           MAE_gain_ceiling_vs_S0=np.mean([abs(r['GammaP']-r['GammaS0']) for r in points]))
writefile('pre/check.json',check)
print(json.dumps(check,indent=2))
