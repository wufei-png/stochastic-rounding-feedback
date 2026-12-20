// Independent job, parallel streams, full endpoint triples and predictable controls.
#define main old_entry
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#include "../../src/sim.cpp"
#pragma GCC diagnostic pop
#undef main
template<int d> struct Trial:Model<d>{
    using V=typename Model<d>::Vec;
    using A=typename Model<d>::Mat;
    using Model<d>::a; using Model<d>::x0; using Model<d>::grid; using Model<d>::M;
    using Model<d>::dot;
    A C;
    int n,N,R; double h; u64 key;
    struct Step{V m,var,grad; A W,P; V weight;};
    std::vector<Step> setup(int len,double t,V &end){
        V ref=x0;
        std::vector<Step> out(len);
        for(auto &p:out){
            p.m=ref;
            V vel;
            for(int j=0;j<d;j++)vel[j]=ref[j]-a[j];
            for(int j=0;j<d;j++)ref[j]-=t*dot(M[j],vel);
        }
        end=ref;
        A P{};
        V var{};
        for(int j=0;j<d;j++)P[j][j]=1.;
        for(int k=len-1;k>=0;k--){
            auto &v=out[k];
            v.var=var;
            for(int i=0;i<d;i++){
                for(int j=0;j<d;j++){
                    double f=v.m[j]/grid;
                    f-=std::floor(f);
                    double w=dot(P[i],M[j]);
                    v.W[i][j]=w;
                    v.P[i][j]=P[i][j]-t*w;
                    v.weight[j]+=w*w;
                    var[i]+=t*t*w*w*grid*grid*f*(1-f);
                }
                v.grad[i]=var[i]>1e-30?512/std::sqrt(2*var[i]):0;
            }
            P=v.P;
        }
        return out;
    }
    inline void fresh(V&x,V&y,const V &u,const Step&p,const V&end,double t,double&cv,double*bracket)const{
        V q,ex,ey,dy,dx,v;
        for(int j=0;j<d;j++){
            dx[j]=x[j]-p.m[j];dy[j]=y[j]-p.m[j];
            q[j]=quantize(x[j],u[j],grid)-a[j];
            ex[j]=q[j]-(x[j]-a[j]);
            ey[j]=quantize(p.m[j],u[j],grid)-p.m[j];
            v[j]=y[j]-a[j]+ey[j];
            if(bracket){
                double r=std::abs(dx[j])/grid; r-=std::floor(r);
                *bracket+=t*t*p.weight[j]*grid*grid*r*(1-r);
            }
        }
        for(int j=0;j<d;j++){
            if(C[j][j]!=0.){
                // Predictable smooth sign at the nearest grid point, centred at the correct Euler endpoint.
                double b=grid*std::round(end[j]/grid);
                double slope=C[j][j]*(b-a[j]);
                for(int l=0;l<d;l++)if(l!=j)slope+=C[j][l]*(end[l]-a[l]);
                double gx=slope+.5*grid*C[j][j]*score(end[j]-b+dot(p.P[j],dx),p.grad[j]);
                double gy=slope+.5*grid*C[j][j]*score(end[j]-b+dot(p.P[j],dy),p.grad[j]);
                cv-=t*(gx*dot(p.W[j],ex)-gy*dot(p.W[j],ey));
            }
            x[j]-=t*dot(M[j],q);
            y[j]-=t*dot(M[j],v);
        }
    }
    inline void block(V &x,V&y,const V&u,const V&m,double t)const{
        V v,q;
        for(int j=0;j<d;j++){
            q[j]=quantize(x[j],u[j],grid)-a[j];
            v[j]=y[j]-a[j]+(quantize(m[j],u[j],grid)-m[j]);
        }
        for(int j=0;j<d;j++){
            x[j]-=t*dot(M[j],q);
            y[j]-=t*dot(M[j],v);
        }
    }
    void run(const char*path){
        std::cin>>n>>N>>R>>h>>key>>grid;
        for(auto &row:M)for(auto &v:row)std::cin>>v;
        for(double &v:a)std::cin>>v;
        for(double &v:x0)std::cin>>v;
        for(auto &row:C)for(auto &v:row)std::cin>>v;
        if(!std::cin||R<2||n<=0||N<=0)std::abort();
        V l,f;
        auto L=setup(N,h,l),F=setup(N*R,h/R,f);
        constexpr int width=6*d+3;
        std::vector<double> out(size_t(n)*width);
        #pragma omp parallel for schedule(static)
        for(int s=0;s<n;s++){
            Stream gen(mix(key+s));
            V x=x0,y=x0,b=x0,c=x0,z=x0,w=x0,u,u0;
            double cl=0,cf=0,br=0;
            for(int k=0;k<N;k++)for(int j=0;j<R;j++){
                for(double &v:u)v=uniform(gen());
                if(j==0){
                    u0=u;
                    fresh(x,y,u,L[k],l,h,cl,&br);
                }
                block(b,c,u0,F[R*k+j].m,h/R);
                fresh(z,w,u,F[R*k+j],f,h/R,cf,nullptr);
            }
            double *dst=out.data()+size_t(s)*width;
            for(auto &v:{x,y,b,c,z,w})for(double a_:v)*dst++=a_;
            *dst++=cl;*dst++=cf;*dst++=br;
        }
        for(double a_:out)if(!std::isfinite(a_))std::abort();
        std::ofstream file;
        file.exceptions(std::ios::failbit|std::ios::badbit);
        file.open(path,std::ios::binary);
        file.write((char*)out.data(),out.size()*sizeof(double));file.close();
    }
};
int main(int argc,char **argv){
    if(argc!=2)return 2;
    for(size_t i=0;i<erf_table.size();i++)erf_table[i]=std::erf(i/512.);
    int d;std::cin>>d;
    #define RUN(D) case D: Trial<D>().run(argv[1]);break
    switch(d){RUN(3);RUN(4);RUN(5);RUN(6);RUN(11);default:return 3;}
}
