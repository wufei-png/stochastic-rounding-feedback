// Single-threaded marginal characteristic functions, independent (block,coordinate) factors.
// The rows are sorted in decreasing marginal variance. Repeated multiplication
// generates successive harmonics; compare selected ones to direct evaluation.
#include <cmath>
#include <vector>
#include <algorithm>
#include <complex>
using cpx=std::complex<double>;
extern "C" void product(int n, int q, int K, const double* p, const double* ang,
                        cpx* ans, int* nf){
    std::vector<cpx> z(q),w(q);
    std::fill(ans,ans+K,cpx(1,0));
    for(int i=0;i<n;i++){
        const double *a=ang+q*i,*b=p+q*i;
        int m=0;
        std::vector<double> weight;
        for(int r=0;r<q;r++) if(b[r]>0){
            z[m]=std::polar(1.,a[r]);
            w[m]=1.;weight.push_back(b[r]);m++;
        }
        bool done=true;
        for(int k=0;k<K;k++){
            if(k%256==0 && k>0){
                int t=0;
                for(int r=0;r<q;r++) if(b[r]>0) w[t++]=std::polar(1.,k*a[r]);
            }
            cpx s=0.;
            for(int j=0;j<m;j++){
                w[j]*=z[j];
                s+=weight[j]*w[j];
            }
            if(std::norm(ans[k])>1.e-26) ans[k]*=s;
            if(std::norm(ans[k])>1.e-26) done=false;
        }
        // If only low frequencies survive, use direct evaluation for remaining factors.
        if(done) { *nf=i+1;return; }
        if(i%8==7){
            std::vector<int> live;
            for(int k=0;k<K;k++) if(std::norm(ans[k])>1.e-26) live.push_back(k);
            if(live.size()<64){
                for(int k:live) for(int t=i+1;t<n;t++){
                    cpx s=0.;
                    for(int r=0;r<q;r++) if(p[q*t+r]>0)
                        s+=p[q*t+r]*std::polar(1.,(k+1)*ang[q*t+r]);
                    ans[k]*=s;
                    if(std::norm(ans[k])<=1.e-26) break;
                }
                *nf=-(i+1);return;
            }
        }
    }
    *nf=n;
}
