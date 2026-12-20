// Diagnostic replay of the existing off and block_off paths at zero link.
// Exact linear split for the last coordinate at the block boundary.
#define main original_entry
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#include "../../src/sim.cpp"
#undef main
#pragma GCC diagnostic pop
using Four=Model<4>;
using Vec=Four::Vec;
constexpr int width=29;

Vec read3(Vec z,const Vec &u) {
    for(int i=0;i<3;++i) z[i]=quantize(z[i],u[i],1.);
    z[0]-=.5;
    return z;
}
void move_one(const Four &m,Vec &x,const Vec &q,double h) {
    for(int i=0;i<4;++i) x[i]-=h*m.dot(m.M[i],q);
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
    if(argc!=2 || !std::cin || d!=4 || m.M[0][3]!=0. || R!=2 || task!="family") return 2;
    auto s=m.setup(N,1,h,true);
    double eta=h/2;
    std::vector<double> out(size_t(n)*width);
    #pragma omp parallel for schedule(static)
    for(int id=0;id<n;++id) {
        Stream gen(mix(key+id));
        Vec x=m.a,b=x,y{},full=x;
        double integration=0.,mid=0.,start=0.;
        double *r=out.data()+size_t(id)*width;
        for(int k=0;k<N;++k) {
            Vec u;
            for(auto &v:u) v=uniform(gen());
            auto q=read3(x,u),q1=read3(b,u);
            double t=q[1]-q[2],l=q1[1]-q1[2],old=b[3];
            double w=s.control[k].W[3][1],w2=w*w;
            r[8]+=t!=0.;
            r[9]+=std::abs(q[1])+std::abs(q[2]);
            r[10]+=w2*2*std::abs(y[1]);
            r[11]+=w2*(std::abs(x[1])+std::abs(x[2])-2*std::abs(y[1]));
            r[12]+=w2*(x[1]*x[1]+x[2]*x[2]);
            r[13]+=std::abs(x[1])>=1 || std::abs(x[2])>=1;
            double d=s.control[k].W[3][3],d2=d*d;
            r[24]+=d2*std::abs(x[3]);
            r[25]+=d2*(std::abs(full[3])-std::abs(x[3]));
            r[26]+=d2*full[3]*full[3];
            for (int l=1;l<=2;++l)
                r[27]+=w2*(std::abs(full[l])-full[l]*full[l]-std::abs(x[l])+x[l]*x[l]);
            r[28]+=std::abs(full[1])>=1 || std::abs(full[2])>=1 || std::abs(full[3])>=1;
            auto fq=read3(full,u);
            fq[3]=quantize(full[3],u[3],1.);
            move_one(m,full,fq,h);
            move_one(m,x,q,h);
            move_one(m,b,q1,eta);
            auto q2=read3(b,u);
            double l2=q2[1]-q2[2];
            r[14]+=l!=0. || l2!=0.;
            r[15]+=l!=l2;
            r[16]+=(l!=0. && l2==0.);
            move_one(m,b,q2,eta);
            Vec ey=y;
            ey[0]+=(u[0]<.5 ? .5 : -.5);
            move_one(m,y,ey,h);
            // Measured in h units, before the 1/2 kink.
            integration=(1-h)*integration+.25*h*(old+.25*l);
            start=(1-h)*start-.25*(l-t);
            mid=(1-h)*mid-.125*(l2-l);
        }
        std::copy(x.begin(),x.end(),r);
        std::copy(b.begin(),b.end(),r+4);
        std::copy(full.begin(),full.end(),r+20);
        r[17]=integration;
        r[18]=start;
        r[19]=mid;
    }
    std::ofstream f;
    f.exceptions(std::ios::failbit|std::ios::badbit);
    f.open(argv[1],std::ios::binary);
    f.write(reinterpret_cast<char*>(out.data()),out.size()*sizeof(double));
    f.close();
}
