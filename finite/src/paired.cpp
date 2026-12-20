// Paired fresh and R=2 large-block paths with exact fourth-input interventions.
// Use the archived stream, continuous grid rules, Euler powers and controls.
#define main original_entry
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#include "../../src/sim.cpp"
#undef main
#pragma GCC diagnostic pop
using Four=Model<4>;
using Vec=Four::Vec;
constexpr int width=36;

template<bool muted>
inline Vec read(const Four &m,const Vec &x,const Vec &u) {
    Vec q;
    for(int j=0;j<4;++j)
        q[j]=muted && j==3 ? x[j] : quantize(x[j],u[j],1.)-m.a[j];
    return q;
}
inline void step(const Four &m,Vec &x,const Vec &q,double h) {
    for(int j=0;j<4;++j) x[j]-=h*m.dot(m.M[j],q);
}
inline void ystep(const Four &m,Vec &y,double noise,double h) {
    Vec w=y;
    w[0]+=noise;
    step(m,y,w,h);
}
inline Vec residual(Vec q,const Vec &x,const Vec &a) {
    for(int j=0;j<4;++j) q[j]-=x[j]-a[j];
    return q;
}

void paired(const Four &m,const Four::Scheme &s,u64 key,double *dest) {
    Stream gen(mix(key));
    Vec x=m.a, xm=x, b=x, bm=x, y{},yb{},cv{},cm{};
    // Count fourth reads, repeated reads and small pre-update values.
    double count[6]={};
    const double h=s.step, eta=h*.5;
    const bool zero=m.M[0][3]==0.;
    for(int k=0;k<s.length;++k) {
        Vec u;
        for(double &v:u) v=uniform(gen());
        const auto &c=s.control[k];
        auto q=read<false>(m,x,u), r=read<true>(m,xm,u);
        Vec ex=residual(q,x,m.a),em=residual(r,xm,m.a),dx=x,dm=xm;
        dx[0]-=.5;
        dm[0]-=.5;
        const double noise=(u[0]<.5 ? .5 : -.5);
        for(int i=1;i<(zero?3:4);++i) {
            double gy=score(m.dot(c.P[i],y),c.inv[i])*(c.W[i][0]*noise);
            cv[i]-=h*(score(m.dot(c.P[i],dx),c.inv[i])*m.dot(c.W[i],ex)-gy);
            cm[i]-=h*(score(m.dot(c.P[i],dm),c.inv[i])*m.dot(c.W[i],em)-gy);
        }
        count[0]+=q[3]!=0.;
        count[1]+=std::abs(x[3])<=eta;
        step(m,x,q,h);
        step(m,xm,r,h);
        ystep(m,y,noise,h);
        const Vec first=read<false>(m,b,u);
        count[2]+=std::abs(b[3])<=eta;
        step(m,b,first,eta);
        const Vec second=read<false>(m,b,u);
        count[3]+=first[3]!=0.;
        count[4]+=second[3]!=0.;
        count[5]+=first[3]!=0. && first[3]==second[3];
        step(m,b,second,eta);
        step(m,bm,read<true>(m,bm,u),eta);
        step(m,bm,read<true>(m,bm,u),eta);
        ystep(m,yb,noise,eta);
        ystep(m,yb,noise,eta);
    }
    y[0]+=.5;
    yb[0]+=.5;
    double *p=dest;
    for(auto &v:{x,y,xm,b,yb,bm}) for(double a:v) *p++=a;
    for(auto &v:{cv,cm}) for(int j=1;j<4;++j) *p++=v[j];
    for(double a:count) *p++=a;
    if(p!=dest+width) std::abort();
}

int main(int argc,char **argv) {
    Four m;
    std::string task;
    int d,n,N,R;
    double h;
    u64 key;
    std::cin>>task>>d>>n>>N>>R>>h>>key>>m.grid;
    for(auto &r:m.M) for(auto &v:r) std::cin>>v;
    for(auto &v:m.a) std::cin>>v;
    for(auto &v:m.x0) std::cin>>v;
    if(argc!=2 || !std::cin || task!="family" || d!=4 || R!=2 || m.grid!=1 ||
       m.a!=m.x0 || m.a!=Vec{.5,0.,0.,0.} || N<1 || n<1 || h<=0) return 2;
    for(size_t k=0;k<erf_table.size();++k) erf_table[k]=std::erf(k/512.);
    auto s=m.setup(N,1,h,true);
    std::vector<double> out(size_t(n)*width);
    #pragma omp parallel for schedule(static)
    for(int id=0;id<n;++id) paired(m,s,key+id,out.data()+size_t(id)*width);
    for(double x:out) if(!std::isfinite(x)) throw std::runtime_error("nonfinite");
    std::ofstream file;
    file.exceptions(std::ios::failbit|std::ios::badbit);
    file.open(argv[1],std::ios::binary);
    file.write(reinterpret_cast<char*>(out.data()),out.size()*sizeof(double));
    file.close();
}
