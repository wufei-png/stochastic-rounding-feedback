// Gaussian integration for isolated one-block replacements only. No chain simulation.
#define main old_entry
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#include "../../src/sim.cpp"
#pragma GCC diagnostic pop
#undef main
#include <iomanip>
template<int d> struct Local:Model<d>{
    using V=typename Model<d>::Vec;
    using A=typename Model<d>::Mat;
    using Model<d>::M; using Model<d>::grid; using Model<d>::a; using Model<d>::dot;
    A C;
    struct Row { V ref[5]; A root,P,T; V suffix,dec; };
    template<class X>void take(X&v){std::cin.read((char*)&v,sizeof(v));if(!std::cin)std::abort();}
    // Integral of the loss at b+x minus its constant and a separately specified
    // linear control. Common normal mean zero with axis standard deviations s.
    double diff(V b,V s,V x,V y,V ctrl){
        double val=0.;
        for(int j=0;j<d;j++)if(C[j][j]!=0){
            double grad=0;
            for(int i=0;i<d;i++)if(i!=j)
                grad+=C[j][i]*(b[i]-a[i]);
            val+=grad*(x[j]-y[j]-ctrl[j]);
            for(int i=0;i<j;i++)val+=C[j][i]*(x[j]*x[i]-y[j]*y[i]);
            const double cell=std::floor(b[j]/grid)*grid;
            double slope=cell+grid*.5-a[j],sig=s[j];
            double w=slope*(x[j]-y[j]-ctrl[j]);
            // relative to affine extension from this cell, add outward positive parts
            for(int k:{-1,1}){
                double dist=k>0?cell+grid-b[j]:b[j]-cell;
                double z=k*x[j],u=k*y[j];
                for(double r=dist;r<=9*sig+std::max({0.,z,u});r+=grid){
                    auto excess=[&](double h){
                        if(sig==0||std::abs(h)>9*sig)return std::max(h,0.);
                        double q=h/sig;
                        return .39894228040143268*sig*std::exp(-.5*q*q)+.5*h*std::erfc(-.70710678118654752*q);
                    };
                    double pr=sig>0?.5*std::erfc(.70710678118654752*r/sig):0.;
                    w+=grid*(excess(z-r)-excess(u-r)-k*pr*ctrl[j]);
                }
            }
            val+=C[j][j]*w;
        }
        return val;
    }
    void integrate(){
        int n,R,num;u64 key;double h;
        take(n);take(R);take(num);take(key);take(h);take(grid);take(M);take(C);take(a);
        std::vector<Row> rows(n);
        for(auto &r:rows)take(r);
        V end=rows.back().ref[R];
        double res[16][2]={};
        #pragma omp parallel for schedule(static)
        for(int batch=0;batch<16;batch++){
            Stream gen(mix(key+batch));
            std::normal_distribution<double> normal;
            struct Rand {
                using result_type [[maybe_unused]]=u64;
                Stream& engine;
                static constexpr u64 min(){return 0;}
                static constexpr u64 max(){return ~u64(0);}
                u64 operator()(){return engine();}
            } rng{gen};
            for(auto &r:rows)for(int l=0;l<num;l++){
                V draw,gauss,x,init,b,noise{},ctrl{},xx,yy,cc;
                for(int j=0;j<d;j++){draw[j]=uniform(gen());gauss[j]=normal(rng);}
                for(int j=0;j<d;j++){
                    init[j]=dot(r.root[j],gauss);
                    x[j]=r.ref[0][j]+init[j];
                }
                for(int j=0;j<d;j++){
                    b[j]=end[j]+dot(r.T[j],init);
                }
                for(int step=0;step<R;step++){
                    V code,sch,ex;
                    for(int j=0;j<d;j++){
                        code[j]=quantize(x[j],draw[j],grid)-a[j];
                        ex[j]=code[j]-(x[j]-a[j]);
                        sch[j]=noise[j]+quantize(r.ref[step][j],draw[j],grid)-r.ref[step][j];
                    }
                    for(int j=0;j<d;j++){
                        if(!step)ctrl[j]=-h*dot(M[j],ex);
                        x[j]-=h/R*dot(M[j],code);
                        noise[j]-=h/R*dot(M[j],sch);
                    }
                }
                for(int j=0;j<d;j++){
                    yy[j]=dot(r.P[j],noise);
                    cc[j]=dot(r.P[j],ctrl)-yy[j];
                    xx[j]=dot(r.P[j],x)-dot(r.P[j],r.ref[R])-(b[j]-end[j]);
                }
                res[batch][0]+=diff(b,r.suffix,xx,yy,cc);
                res[batch][1]+=diff(end,r.dec,xx,yy,cc);
            }
        }
        for(auto &pair:res)std::cout<<std::setprecision(17)<<pair[0]/num<<" "<<pair[1]/num<<"\n";
    }
};
int main(){
    int d; std::cin.read((char*)&d,4);
    #define RUN(D) case D: Local<D>().integrate();break
    switch(d){RUN(3);RUN(4);RUN(5);RUN(6);RUN(11);default:return 2;}
    if(std::cin.peek()!=EOF)return 3;
}
