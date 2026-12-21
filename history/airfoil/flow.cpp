// Continuous contact integrator. The step size is used only for the physical
// time horizon and for the linear reference P^l in the accounting identity.
#include <array>
#include <algorithm>
#include <cassert>
#include <cmath>
using Vec=std::array<double,5>;
using Mat=std::array<Vec,5>;
constexpr double g=.25,eta=1./512;
Vec operator+(Vec a,Vec b){for(int i=0;i<5;i++) a[i]+=b[i];return a;}
Vec operator-(Vec a,Vec b){for(int i=0;i<5;i++) a[i]-=b[i];return a;}
Vec operator*(double x,Vec a){for(double &v:a)v*=x;return a;}
Vec mul(const Mat &M,Vec a){
    Vec b{};
    for(int i=0;i<5;i++) for(int j=0;j<5;j++) b[i]+=M[i][j]*a[j];
    return b;
}
// Enumerate face statuses (interior first). Free coordinates solve a principal system.
void choose(const Mat&M,Vec a,Vec base,int mask,Vec& q,Vec& v,int& stick){
    if(!mask){q=base;v=mul(M,a-q);stick=0;return;}
    int choices=1;
    for(int i=0;i<5;i++)if(mask>>i&1)choices*=3;
    for(int k=0;k<choices;k++){
        int f[5],n=0,c=k;
        q=base;stick=0;
        for(int i=0;i<5;i++)if(mask>>i&1){
            int s=c%3;c/=3;
            if(!s){f[n++]=i;stick|=(1<<i);}
            if(s==2)q[i]+=g;
        }
        if(n){
            double A[5][6];
            Vec b=mul(M,a-q);
            for(int i=0;i<n;i++){
                for(int j=0;j<n;j++) A[i][j]=M[f[i]][f[j]];
                A[i][n]=b[f[i]];
            }
            for(int j=0;j<n;j++)for(int i=j+1;i<n;i++){
                double c=A[i][j]/A[j][j];
                for(int h=j+1;h<=n;h++) A[i][h]-=c*A[j][h];
            }
            for(int i=n-1;i>=0;i--){
                double x=A[i][n];
                for(int j=i+1;j<n;j++)x-=A[i][j]*A[j][n];
                A[i][n]=x/A[i][i];q[f[i]]+=A[i][n];
            }
        }
        v=mul(M,a-q);
        bool ok=true;
        for(int i=0;i<5;i++)if(mask>>i&1){
            if(stick>>i&1){if(q[i]<base[i]-1e-12||q[i]>base[i]+g+1e-12)ok=false;v[i]=0;}
            else if((q[i]==base[i]?1:-1)*v[i]>1e-12)ok=false;
        }
        if(ok)return;
    }
    assert(false);
}
int block(const Mat&M, Vec a,Vec&x,const double*u,double h,Vec& w,Vec& first,Vec& net){
    Vec base,lo,hi,q,v,target{};
    for(int i=0;i<5;i++)w[i]=base[i]=lo[i]=hi[i]=g*ceil(x[i]/g-u[i]);
    int mask=0,returns=0,visits=0;
    double left=h;
    while(left>1e-14){
        assert(++visits<500);
        int stick;
        choose(M,a,base,mask,q,v,stick);
        double dt=left;
        int j=-1;
        for(int i=0;i<5;i++){
            if(stick>>i&1){
                if(q[i]>base[i]+1e-10&&q[i]<base[i]+g-1e-10)returns|=1<<i;
                continue;
            }
            if(fabs(v[i])<1e-13)continue;
            target[i]=q[i]+g*(u[i]-(v[i]<0));
            double ti=(target[i]-x[i])/v[i];
            assert(ti>=-1e-11);
            if(ti<dt){dt=std::max(0.,ti);j=i;}
        }
        net=net+dt*(q-w);
        x=x+dt*v;left-=dt;
        if(j<0||left<1e-14)break;
        for(int i=0;i<5;i++)if(!(stick>>i&1))base[i]=q[i];
        mask=stick|(1<<j);
        x[j]=target[j];base[j]=q[j]-(v[j]<0?g:0.);
        if(v[j]>0&&base[j]+g>hi[j]){hi[j]=base[j]+g;first[j]+=left*g;}
        else if(v[j]<0&&base[j]<lo[j]){lo[j]=base[j];first[j]-=left*g;}
        else returns|=1<<j;
    }
    return __builtin_popcount((unsigned)returns);
}
extern "C" void flow(int n,int T,int R,const double*model,const double*u,double*out,
                     const double* Powers){
    Mat M{},P[2];Vec a;
    for(int i=0;i<5;i++){
        a[i]=model[25+i];
        for(int j=0;j<5;j++){
            M[i][j]=model[5*i+j];
            for(int k=0;k<2;k++)P[k][i][j]=Powers[k*25+5*i+j];
        }
    }
    for(int b=0;b<n;b++){
        Vec x{},d[4]{};
        int cnt=0;
        for(int s=0;s<T;s+=R){
            const Mat &A=P[s+R>T];
            double h=eta*std::min(T-s,R);
            Vec start=x,w,first{},net{};
            cnt+=block(M,a,x,u,h,w,first,net);u+=5;
            d[0]=mul(A,d[0]-(start-a))+(start-a)-h*mul(M,start-a);
            d[1]=mul(A,d[1])-h*mul(M,w-start);
            d[2]=mul(A,d[2])-mul(M,first);
            d[3]=mul(A,d[3])-mul(M,net-first);
        }
        for(double y:x)*out++=y;
        for(auto z:d)for(double y:z)*out++=y;
        *out++=cnt/(5.*((T+R-1)/R));
    }
}
