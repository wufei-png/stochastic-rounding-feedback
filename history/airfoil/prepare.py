import numpy as np,json
order=np.random.Generator(np.random.PCG64(291)).permutation(1503)
np.savetxt('data/order.txt',order,fmt='%d')
rows=open('data/airfoil_self_noise.dat','rb').read().splitlines()
assert len(rows)==1503
tr=np.array([list(map(float,rows[i].split())) for i in order[:1202]])
assert tr.shape==(1202,6) and np.isfinite(tr).all()
m=tr.mean(0);s=tr.std(0)
Z=(tr-m)/s
S=Z.T@Z/len(tr)
H=S[:5,:5]+.05*np.eye(5);b=S[:5,5];a=np.linalg.solve(H,b)
obj={k:v.tolist() for k,v in dict(mean=m,sd=s,S=S,H=H,b=b,a=a,eigen=np.linalg.eigvalsh(H),phase=(a*4)%1,step1=b/128).items()}
with open('data/start.json','x') as f: json.dump(obj,f,indent=2)
np.savetxt('data/model.txt',np.vstack([H,a]),fmt='%.17g')
print('means+sd',m,s);print(H);print('a, phase, eigen, b, step g: ',a,obj['phase'],obj['eigen'],b,obj['step1'])
