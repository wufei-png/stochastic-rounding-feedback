// Fixed-size CPU kernel. Configuration on stdin, rows ordered by source ID.
// All draws are made by source, independent of worker assignment.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>
#include <omp.h>

using u64 = std::uint64_t;
constexpr u64 golden = 0x9e3779b97f4a7c15ULL;

u64 mix(u64 z) {
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

struct Stream {
    u64 s[4];
    static u64 rot(u64 x, int b) { return (x << b) | (x >> (64-b)); }
    explicit Stream(u64 base) {
        for (auto &word : s) word = mix(base += golden);
    }
    u64 operator()() {
        u64 z = rot(s[1]*5,7)*9, tmp = s[1]<<17;
        s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3];
        s[2] ^= tmp; s[3] = rot(s[3],45);
        return z;
    }
};

double uniform(u64 word) { return (double(word >> 12)+0.5)*0x1p-52; }
inline double quantize(double x, double u, double grid) {
    double z = x / grid, cell = std::floor(z);
    return grid*(cell + (z-cell > u));
}

// Approximation quality affects variance only. The multiplier is predictable.
std::array<double,4097> erf_table;
inline double score(double x, double inv) {
    double z = std::min(4096., std::abs(x)*inv);
    return std::copysign(erf_table[int(z+.5)], x);
}

template<int D> struct Model {
    using Vec = std::array<double,D>;
    using Mat = std::array<Vec,D>;
    Mat M;
    Vec a,x0;
    double grid;
    static double dot(const Vec &row, const Vec &x) {
        double total=0;
        for (int j=0; j<D; ++j) total += row[j]*x[j];
        return total;
    }
    struct Control {
        Mat W{}, P{};
        Vec inv{};
    };
    struct Scheme {
        int length, period;
        double step;
        std::vector<Vec> ref;
        std::vector<Control> control;
    };
    Scheme setup(int length, int period, double step, bool cv) const {
        Scheme s{length,period,step,{},{}};
        s.ref.push_back(x0);
        for (int k=0; k<length; ++k) {
            Vec next=s.ref.back(), delta;
            for (int j=0; j<D; ++j) delta[j]=next[j]-a[j];
            for (int i=0; i<D; ++i) next[i]-=step*dot(M[i],delta);
            s.ref.push_back(next);
        }
        if (!cv) return s;
        if (period!=1 || D!=4) throw std::runtime_error("invalid control");
        // P=A^(length-k), W=A^(length-k-1) M. Direct variance from source 1.
        s.control.resize(length);
        Mat B{};
        for(int i=0;i<D;++i) B[i][i]=1;
        Vec var{};
        for(int k=length-1;k>=0;--k) {
            auto &v=s.control[k];
            for(int i=1;i<D;++i) {
                for(int j=0;j<D;++j) {
                    v.W[i][j]=dot(B[i],M[j]);
                    v.P[i][j]=B[i][j]-step*v.W[i][j];
                }
                var[i]+=std::pow(.5*step*v.W[i][0],2);
                v.inv[i]=var[i]>1e-36 ? 512/std::sqrt(2*var[i]) : 0;
            }
            B=v.P;
        }
        return s;
    }
    // For each saved time, emit X and Y (Airfoil emits X and the native code).
    // Four-dimensional fresh runs append three mean-zero innovation sums.
    void simulate(const Scheme &s, const std::vector<Vec> &draw, int stride,
                  bool native, int prefix, double *&out) const {
        Vec x=x0, dy{}, cv{};
        for (int k=0; k<s.length; ++k) {
            const Vec &u=draw[stride*(k-k%s.period)], &m=s.ref[k];
            Vec q{},e{};
            for (int j=0; j<D; ++j) {
                q[j]=quantize(x[j],u[j],grid)-a[j];
                if(!native) e[j]=dy[j]+(quantize(m[j],u[j],grid)-m[j]);
            }
            if constexpr(D==4) {
                if (!s.control.empty()) {
                    const auto &c=s.control[k];
                    Vec dx,ex,ey;
                    for(int j=0;j<D;++j) {
                        dx[j]=x[j]-a[j];
                        ex[j]=q[j]-dx[j];
                        ey[j]=e[j]-dy[j];
                    }
                    for (int i=1;i<D;++i) {
                        double gx=score(dot(c.P[i],dx),c.inv[i]);
                        double gy=score(dot(c.P[i],dy),c.inv[i]);
                        cv[i]-=s.step*(gx*dot(c.W[i],ex)-gy*dot(c.W[i],ey));
                    }
                }
            }
            for(int i=0; i<D; ++i) {
                x[i]-=s.step*dot(M[i],q);
                if(!native) dy[i]-=s.step*dot(M[i],e);
            }
            if(k+1==prefix || k+1==s.length) {
                for(auto z:x) *out++=z;
                for(int i=0;i<D;++i)
                    *out++=native ? quantize(x[i],draw[(k+1)-(k+1)%s.period][i],grid)
                                  : s.ref[k+1][i]+dy[i];
            }
        }
        if (!s.control.empty()) for(int i=1;i<D;++i) *out++=cv[i];
    }
    void run(std::string mode, int n, int N, int R, double h, u64 key,
             std::ofstream &file, const std::vector<Vec> &given) const {
        bool yacht=mode=="yacht", air=mode=="airfoil", cv=mode=="family";
        std::vector<Scheme> all;
        int prefix=0;
        if (air || yacht) {
            prefix=1024;
            for(int p: air ? std::vector<int>{1,64,256,512,10000} : std::vector<int>{1,16,32,64})
                all.push_back(setup(N,p,h,false));
        } else {
            all.push_back(setup(N,1,h,cv));
            if(R>1) {
                all.push_back(setup(N*R,R,h/R,false));
                all.push_back(setup(N*R,1,h/R,cv));
            }
        }
        int width=0;
        for(const auto &s:all) width+=2*D*(1+(prefix>0))+(s.control.empty()?0:3);
        std::vector<double> output(size_t(n)*width);
        #pragma omp parallel
        {
            std::vector<Vec> u(N*R+int(air));
            #pragma omp for schedule(static)
            for(int id=0;id<n;++id) {
                if(!given.empty()) u=given;
                else if(yacht) {
                    std::mt19937_64 gen(mix(key+id+golden));
                    for(auto &row:u) for(auto &v:row) v=uniform(gen());
                } else {
                    Stream gen(air ? key+4*id*golden : mix(key+id));
                    for(auto &row:u) for(auto &v:row) v=uniform(gen());
                }
                double *ptr=output.data()+size_t(id)*width;
                for(size_t j=0;j<all.size();++j)
                    simulate(all[j],u,j==0 ? R : 1,air,prefix,ptr);
                if(ptr!=output.data()+size_t(id+1)*width) std::abort();
            }
        }
        for(double v:output) if(!std::isfinite(v)) throw std::runtime_error("nonfinite endpoint");
        file.write(reinterpret_cast<char*>(output.data()),sizeof(double)*output.size());
    }
};

template<int D> void execute(std::ofstream &file, std::string mode) {
    Model<D> m;
    int n,N,R;
    double h;
    u64 key;
    std::cin>>n>>N>>R>>h>>key>>m.grid;
    for(auto &row:m.M) for(auto &v: row) std::cin>>v;
    for(auto &v:m.a) std::cin>>v;
    for(auto &v:m.x0) std::cin>>v;
    std::vector<typename Model<D>::Vec> given;
    if(mode=="given") {
        given.resize(N*R);
        for(auto &row:given) for(auto &v:row) std::cin>>v;
    }
    if(!std::cin || n<1 || N<1 || R<1 || m.grid<=0 || h<=0) throw std::runtime_error("bad specification");
    m.run(mode,n,N,R,h,key,file,given);
}

int main(int argc,char **argv) {
    if(argc!=2) return 1;
    for(size_t k=0;k<erf_table.size();++k) erf_table[k]=std::erf(k/512.);
    std::ofstream file;
    file.exceptions(std::ios::failbit|std::ios::badbit);
    file.open(argv[1],std::ios::binary);
    int d; std::string mode;
    std::cin>>mode>>d;
    switch(d) {
        case 1: execute<1>(file,mode);break;
        case 3: execute<3>(file,mode);break;
        case 4: execute<4>(file,mode);break;
        case 5: execute<5>(file,mode);break;
        case 6: execute<6>(file,mode);break;
        case 10:execute<10>(file,mode);break;
        default: return 2;
    }
    file.close();
}
