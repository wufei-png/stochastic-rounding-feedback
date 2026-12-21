// Deterministic interval/rotation kernel. Sum masses on integer cumulative codes.
#include <cmath>
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <map>
#include <array>
using namespace std;
using Law=map<int,double>;
const int windows[2]={1024,4160};
struct Problem{
    double A,alpha,p;
    int k;
    double removed=0;
    void part(int t,int c,int l,double low,double high,double mass,Law& dst) {
        if(low>=high)return;
        const double y=alpha*(t*A-c);
        int n=(int)floor(y);
        double f=y-n;
        for(int q=n;q<=n+1;q++){
            double a=q==n?max(low,f):low,b=q==n?high:min(high,f);
            if(b<=a)continue;
            if(l==1) dst[c+q]+=(b-a)*mass;
            else if(q==k||q==k+1){
                // After entering target pair, total highs are a clipped ceiling.
                double u0=y-k+(l-1)*(alpha*p);
                int first=clamp((int)ceil((u0-b)/alpha),0,l);
                int last=clamp((int)ceil((u0-a)/alpha),0,l);
                auto it=dst.lower_bound(c+l*k+first);
                for(int j=first;j<=last;j++){
                    double L=j==l?a:max(a,u0-j*alpha);
                    double H=j==0?b:min(b,u0-(j-1)*alpha);
                    if(H>L){
                        it=dst.try_emplace(it,c+l*k+j,0.);
                        it->second+=(H-L)*mass;
                        ++it;
                    }
                }
            } else part(t+1,c+q,l-1,a,b,mass,dst);
        }
    }
    void solve(int i,int T,int R){
        Law law{{0,1}};removed=0;
        for(int t=0;t<T;t+=R){
            Law next;
            for(auto e:law){
                if(e.second<1e-27)removed+=e.second;
                else part(t,e.first,min(T-t,R),0,1,e.second,next);
            }
            law.swap(next);
        }
        double sum=0,mu=0,m2=0;
        for(auto e:law){
            double y=alpha*(T*A-e.first),f=y-floor(y);
            sum+=e.second;mu+=e.second*.25*y;
            m2+=e.second*.0625*(y*y+f*(1-f));
        }
        assert(abs(sum-1)<1e-9&&removed<1e-18);
        printf("%d %d %d %.17g %.17g %.17g %.17g\n",T,R,i,mu/sum,m2/sum,sum,removed);
    }
};
int main(){
    double model[30]; for(double &a:model)assert(scanf("%lf",&a)==1);
    for(int i=0;i<5;i++){
        Problem q{};
        q.A=4*model[25+i];q.k=floor(q.A);q.p=q.A-q.k;q.alpha=model[i*6]/512;
        for(int T:windows)for(int R:{1,64,256,512,10000})q.solve(i,T,R);
    }
}
