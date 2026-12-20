// Post hoc intervention. Use the frozen kernel's RNG, reference and predictable scores.
#define main original_entry
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#include "sim.cpp"
#undef main
#pragma GCC diagnostic pop

int main(int argc,char **argv) {
    if(argc!=2) return 1;
    for(size_t k=0;k<erf_table.size();++k) erf_table[k]=std::erf(k/512.);
    Model<4> m;
    using Vec=Model<4>::Vec;
    std::string task;
    int d,n,N,R;
    double h;
    u64 key;
    std::cin>>task>>d>>n>>N>>R>>h>>key>>m.grid;
    for(auto &r:m.M) for(auto &v:r) std::cin>>v;
    for(auto &v:m.a) std::cin>>v;
    for(auto &v:m.x0) std::cin>>v;
    if(!std::cin || task!="family" || d!=4 || R!=2 || m.grid!=1 || m.a!=m.x0) return 2;
    auto s=m.setup(N,1,h,true);
    std::vector<double> records(size_t(n)*9);
    #pragma omp parallel for schedule(static)
    for(int id=0;id<n;++id){
        Stream gen(mix(key+id));
        Vec x=m.x0,dy{};
        double sum=0.;
        for(int k=0;k<N;++k) {
            Vec q,e,dx,ex,ey;
            for(int j=0;j<4;++j) {
                double u=uniform(gen());
                dx[j]=x[j]-m.a[j];
                // Sole change from X: fourth input enters exactly. The full M remains.
                q[j]=j==3 ? dx[j] : quantize(x[j],u,1)-m.a[j];
                ex[j]=q[j]-dx[j];
                ey[j]=quantize(m.a[j],u,1)-m.a[j];
                e[j]=dy[j]+ey[j];
            }
            // Consume the otherwise unused second microstep uniforms.
            for(int j=0;j<4;++j) gen();
            const auto &c=s.control[k];
            double gx=score(m.dot(c.P[3],dx),c.inv[3]);
            double gy=score(m.dot(c.P[3],dy),c.inv[3]);
            sum-=h*(gx*m.dot(c.W[3],ex)-gy*m.dot(c.W[3],ey));
            for(int j=0;j<4;++j){
                x[j]-=h*m.dot(m.M[j],q);
                dy[j]-=h*m.dot(m.M[j],e);
            }
        }
        for(int j=0;j<4;++j){
            records[id*9+j]=x[j];
            records[id*9+4+j]=dy[j]+m.a[j];
        }
        records[id*9+8]=sum;
    }
    std::ofstream out;
    out.exceptions(std::ios::failbit|std::ios::badbit);
    out.open(argv[1],std::ios::binary);
    out.write(reinterpret_cast<const char*>(records.data()),records.size()*sizeof(double));
    out.close();
}
