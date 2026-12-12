#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <map>
#include <stdexcept>
#include <vector>
#include <fstream>
#include <string>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#ifdef __linux__
#include <sys/prctl.h>
#include <signal.h>
#endif

using Perm = std::array<unsigned char, 8>;
struct Rule { int a,b,c,sign,check; };

template<int D> struct Engine {
    std::vector<Perm> elements, inverses;
    std::vector<unsigned short> codes;
    std::map<std::vector<int>,std::vector<int>> classes;
    std::vector<int> seeds, assignments, values;
    std::vector<std::vector<Rule>> schedule;
    std::vector<int> orbit, stabilizer, inverse_row;
    std::vector<unsigned short> table;
    int size, solutions = 0;
    const unsigned short* active=nullptr;
    const unsigned short* mapped=nullptr;
    size_t offset=0, mapped_count=0;
    std::ofstream out;
    unsigned code(const Perm& a) const {
        unsigned v=0;
        for (int i=0;i<D;i++) v |= unsigned(a[i]) << (3*i);
        return v;
    }
    int conjugate(int lhs,int rhs) const {
        const auto &a=elements[lhs], &b=elements[rhs], &inv=inverses[lhs];
        unsigned v=0;
        for(int i=0;i<D;i++) v |= unsigned(inv[b[a[i]]]) << (3*i);
        return codes[v];
    }
    Engine() : codes(1u<<(3*D)) {
        Perm p={0,1,2,3,4,5,6,7};
        do {
            Perm inverse=p;
            for (int i=0;i<D;i++) inverse[p[i]]=i;
            unsigned seen=0;
            std::vector<int> types;
            for(int i=0;i<D;i++) if(!(seen&(1u<<i))) {
                int j=i,n=0;
                do { seen|=1u<<j;j=p[j];n++; } while(j!=i);
                types.push_back(n);
            }
            std::sort(types.begin(),types.end());
            int index=elements.size();
            codes[code(p)]=index;
            elements.push_back(p);inverses.push_back(inverse);
            classes[types].push_back(index);
        } while(std::next_permutation(p.begin(),p.begin()+D));
    }
    void prepare_class(const std::vector<int>& indices) {
        orbit=indices; size=orbit.size();stabilizer.clear();inverse_row.resize(size);
        std::vector<unsigned short> local(elements.size());
        for(int i=0;i<size;i++) local[orbit[i]]=i;
        for(int i=0;i<(int)elements.size();i++)
            if(conjugate(i,orbit[0])==orbit[0]) stabilizer.push_back(i);
        for(int i=0;i<size;i++)inverse_row[i]=local[codes[code(inverses[orbit[i]])]];
        const size_t count=size_t(size)*size;
        if(mapped) {
            if(offset+count>mapped_count) throw std::runtime_error("truncated conjugation cache");
            active=mapped+offset; offset+=count; return;
        }
        table.resize(count);
        for(int i=0;i<size;i++){
            auto ptr=table.data()+size_t(i)*size;
            for(int j=0;j<size;j++) ptr[j]=local[conjugate(orbit[i],orbit[j])];
        }
    }
    void make_cache(const char* path) {
        out.open(path,std::ios::binary);
        if(!out)throw std::runtime_error("opening conjugation cache for writing failed");
        for(auto& kv:classes) if(kv.second.front()!=0) {
            prepare_class(kv.second);
            out.write(reinterpret_cast<const char*>(table.data()),table.size()*sizeof(unsigned short));
        }
        out.close();
        if(out.fail()) throw std::runtime_error("writing conjugation cache failed");
    }
    void map_cache(const char* path) {
        int fd=open(path,O_RDONLY);
        struct stat st;
        if(fd<0||fstat(fd,&st))throw std::runtime_error("opening conjugation cache failed");
        mapped_count=st.st_size/sizeof(unsigned short);
        size_t required=0;
        for(auto& kv:classes)if(kv.second.front()!=0)required+=kv.second.size()*kv.second.size();
        if(mapped_count!=required)throw std::runtime_error("invalid conjugation cache size");
        void* m=mmap(nullptr,st.st_size,PROT_READ,MAP_SHARED,fd,0);
        close(fd);
        if(m==MAP_FAILED)throw std::runtime_error("mapping conjugation cache failed");
        mapped=static_cast<unsigned short*>(m);
    }
    bool apply(int depth) {
        for(const Rule& r:schedule[depth]) {
            int row=values[r.a]; if(r.sign<0) row=inverse_row[row];
            int value=active[size_t(row)*size+values[r.b]];
            if(r.check) { if(value!=values[r.c]) return false; }
            else values[r.c]=value;
        }
        return true;
    }
    void output() {
        unsigned closure=1U;
        for(;;) {
            unsigned expanded=closure;
            for(int seed:seeds) {
                const auto& p=elements[orbit[values[seed]]];
                for(int i=0;i<D;i++) if(closure&(1U<<i)) expanded|=1U<<p[i];
            }
            if(expanded==closure)break;
            closure=expanded;
        }
        if(closure!=(1U<<D)-1) return;
        for(int seed:seeds){
            const auto& p=elements[orbit[values[seed]]];
            for(int i=0;i<D;i++) std::cout<<int(p[i]);
            std::cout<<' ';
        }
        std::cout<<'\n';
        solutions++;
    }
    void search(int depth,const std::vector<int>& centralizer) {
        if(depth==(int)seeds.size()) { output();return; }
        for(int x=0;x<size;x++) {
            std::vector<int> next;
            bool minimal=true;
            if(centralizer.size()>1) for (int a:centralizer) {
                int y=conjugate(a,orbit[x]);
                if(y<orbit[x]) {minimal=false;break;}
                if(y==orbit[x]) next.push_back(a);
            }
            if(!minimal) continue;
            values[seeds[depth]]=x;
            if(apply(depth)) search(depth+1,next);
        }
    }
    void run() {
        int rank,arcs;
        std::cin>>rank>>arcs;
        if(rank<=0||arcs<rank||arcs>256) throw std::runtime_error("invalid size");
        seeds.resize(rank); values.resize(arcs);schedule.resize(rank);
        for(int& s:seeds) std::cin>>s;
        for(auto& frame:schedule) {
            int n;std::cin>>n;frame.resize(n);
            for(Rule& r:frame) std::cin>>r.a>>r.b>>r.c>>r.sign>>r.check;
        }
        if(!std::cin) throw std::runtime_error("incomplete search plan");
        for(auto& kv:classes){
            if(kv.second.front()==0) continue;
            prepare_class(kv.second);
            if(!mapped)active=table.data();
            values[seeds[0]]=0;
            if(apply(0)) search(1,stabilizer);
        }
    }
};
template<int D> void launch(int argc,char** argv) {
    Engine<D> engine;
    if(argc==4) {
        std::string option=argv[2];
        if(option=="--build") {engine.make_cache(argv[3]);return;}
        if(option=="--cache") engine.map_cache(argv[3]);
        else throw std::runtime_error("unknown cache operation");
    }
    engine.run();
}
int main(int argc,char **argv){
#ifdef __linux__
    const auto parent = getppid();
    if (prctl(PR_SET_PDEATHSIG, SIGKILL) != 0 || getppid() != parent || parent == 1) return 2;
#endif
    std::ios::sync_with_stdio(false);
    if(argc!=2 && argc!=4)return 2;
    switch(std::stoi(argv[1])) {
        case 2:launch<2>(argc,argv);break;
        case 3:launch<3>(argc,argv);break;
        case 4:launch<4>(argc,argv);break;
        case 5:launch<5>(argc,argv);break;
        case 6:launch<6>(argc,argv);break;
        case 7:launch<7>(argc,argv);break;
        case 8:launch<8>(argc,argv);break;
        default:return 2;
    }
}
