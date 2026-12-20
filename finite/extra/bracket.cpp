// Replay only the old large-step regression arm. Record its predictable
// quadratic variation and absolute moment profile, never synthetic endpoints.
#define main original_entry
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#include "../../src/sim.cpp"
#undef main
#pragma GCC diagnostic pop

template<int D>
void replay(std::ofstream &file) {
    Model<D> m;
    using Vec=typename Model<D>::Vec;
    using Mat=typename Model<D>::Mat;
    int n,N,R;
    double h;
    u64 key;
    std::cin>>n>>N>>R>>h>>key>>m.grid;
    for(auto &row:m.M) for(auto &v:row) std::cin>>v;
    for(auto &v:m.a) std::cin>>v;
    for(auto &v:m.x0) std::cin>>v;
    if(!std::cin || R!=4 || N<1 || n<1) throw std::runtime_error("bad input");
    const auto s=m.setup(N,1,h,false);
    std::vector<Vec> wt(N);
    Mat B{};
    for(int j=0;j<D;++j) B[j][j]=1;
    for(int k=N-1;k>=0;--k) {
        auto C=B;
        for(int i=0;i<D;++i) for(int j=0;j<D;++j) {
            double w=m.dot(B[i],m.M[j]);
            wt[k][j]+=std::sqrt(h)*w*w;
            C[i][j]-=h*w;
        }
        B=C;
    }
    constexpr int chunks=16;
    const int cells=2*N*D;
    std::vector<double> paths((D+4)*n), profile(chunks*cells);
    #pragma omp parallel for schedule(static)
    for(int ch=0;ch<chunks;++ch) {
        double *sum=profile.data()+ch*cells;
        for(int id=ch*n/chunks;id<(ch+1)*n/chunks;++id) {
            Stream gen(mix(key+id));
            double *a=paths.data()+id*(D+4);
            Vec x=m.x0;
            for(int k=0;k<N;++k) {
                Vec q;
                for(int j=0;j<D;++j) {
                    double u=uniform(gen()),z=std::abs(x[j]-s.ref[k][j]),g=m.grid;
                    double r=z-g*std::floor(z/g),w=wt[k][j];
                    sum[2*(k*D+j)]+=z;
                    sum[2*(k*D+j)+1]+=z*z;
                    a[0]+=w*g*z;
                    a[1]+=w*z*z;
                    a[2]+=w*r*(g-r);
                    a[3]+=z>=g;
                    q[j]=quantize(x[j],u,g)-m.a[j];
                }
                for(int l=0;l<(R-1)*D;++l) gen();
                for(int j=0;j<D;++j) x[j]-=h*m.dot(m.M[j],q);
            }
            std::copy(x.begin(),x.end(),a+4);
        }
    }
    for(int ch=1;ch<chunks;++ch)
        for(int j=0;j<cells;++j) profile[j]+=profile[ch*cells+j];
    file.write(reinterpret_cast<const char*>(paths.data()),sizeof(double)*paths.size());
    file.write(reinterpret_cast<const char*>(profile.data()),sizeof(double)*cells);
}

int main(int argc,char **argv) {
    if(argc!=2) return 1;
    std::ofstream f;
    f.exceptions(std::ios::failbit|std::ios::badbit);
    f.open(argv[1],std::ios::binary);
    int d;
    std::string task;
    std::cin>>task>>d;
    if(d==6 && task=="yacht_mesh") replay<6>(f);
    else if(d==10 && task=="diabetes") replay<10>(f);
    else return 2;
    f.close();
}
