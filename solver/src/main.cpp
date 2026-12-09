#include "solver.hpp"
#include "report.hpp"
#include "reach.hpp"
#include <csignal>
#include <sys/mman.h>
namespace mc {
struct Reader{Store& store;std::map<Key,Raw> loaded;explicit Reader(Store& s):store(s){}bool value(const Row& a,const Row& b){Key k{sum(a),sum(b)};auto i=loaded.find(k);if(i==loaded.end()){loaded.clear();i=loaded.emplace(k,store.read(k)).first;}return i->second.get(U(rank(a,k.first))*nr(k.second)+rank(b,k.second));}};
inline void query(Store& store,Row a,Row b){Reader r(store);std::cout<<"position="<<posstr(a,b)<<" value="<<val(r.value(a,b))<<"\n";if(!sum(a)||!sum(b)){std::cout<<"terminal\n";return;}for(int i=0;i<6;++i)if(a[i]){auto m=sow(a,b,i);Row x=m.same?m.a:m.b,y=m.same?m.b:m.a;bool w=r.value(x,y);std::cout<<"move="<<i+1<<" same="<<m.same<<" child="<<posstr(x,y)<<" child_value="<<val(w)<<" mover_value="<<val(m.same?w:!w)<<"\n";}}
inline void root_report(Store& s){Reader r(s);opening_report([&](const Row& a,const Row& b){return r.value(a,b);},std::cout);}
struct Mapped{int fd=-1;const uint8_t* data=nullptr;U bytes;Mapped(const std::string& path,U len):bytes(len){fd=open(path.c_str(),O_RDONLY);require(fd>=0,"cannot open legacy raw: "+path);try{struct stat st{};require(!fstat(fd,&st)&&S_ISREG(st.st_mode)&&U(st.st_size)==len,"legacy raw length mismatch");void* p=mmap(nullptr,len,PROT_READ,MAP_PRIVATE,fd,0);require(p!=MAP_FAILED,"legacy mmap failure");data=static_cast<const uint8_t*>(p);}catch(...){close(fd);throw;}}~Mapped(){if(data)munmap(const_cast<uint8_t*>(data),bytes);if(fd>=0)close(fd);}};
inline int compare_legacy(Store& s,const std::string& file,int N){U total=C[N+12][12];Mapped old(file,(total+3)/4);U checked=0,bad=0,invalid=0;for(int n=0;n<=N;++n)for(int A=0;A<=n;++A){check_stop();int B=n-A;Rows a(A),b(B);auto raw=s.read({A,B});std::vector<U> ar(a.a.size()),br(b.a.size());for(W i=0;i<a.a.size();++i){int p=0;for(int j=0;j<6;++j){p+=a.a[i][j];ar[i]+=C[p+j][j+1];}}for(W i=0;i<b.a.size();++i){int p=A;for(int j=0;j<6;++j){p+=b.a[i][j];br[i]+=C[p+j+6][j+7];}}
 for(W i=0;i<a.a.size();++i){if((i&255)==0)check_stop();for(W j=0;j<b.a.size();++j){U ix=ar[i]+br[j];uint8_t v=(old.data[ix>>2]>>((ix&3)*2))&3;bool w=raw.get(U(i)*b.a.size()+j);bool inv=v!=1&&v!=2;if(inv)++invalid;if(inv||(v==2)!=w){++bad;if(bad<=10)std::cout<<"MISMATCH "<<posstr(a.a[i],b.a[j])<<" new="<<w<<" legacy_code="<<int(v)<<" legacy_index="<<ix<<"\n";}++checked;}}
 std::cout<<"checked_block="<<stem({A,B})<<" checked_total="<<checked<<" mismatches="<<bad<<"\n";}
 require(checked==total,"legacy comparison count mismatch");std::cout<<"legacy_checked="<<checked<<" mismatches="<<bad<<" invalid_codes="<<invalid<<"\n";return bad?1:0;}
inline U number(const std::string& s){require(!s.empty()&&s.find_first_not_of("0123456789")==std::string::npos,"invalid number: "+s);size_t p=0;U n=std::stoull(s,&p);require(p==s.size(),"invalid number");return n;}
inline int bounded(const std::string& s,int lo,int hi){U n=number(s);require(n>=U(lo)&&n<=U(hi),"argument out of range: "+s);return int(n);}
inline void usage(){std::cout<<"mancala solve --out DIR [--max-stones 48] [--threads 16] [--raw|--zlib-level 3] [--cache-mb 8192] [--disk-limit-gb 120] [--stop-after-blocks K]\n"
"mancala query --out DIR a1 a2 a3 a4 a5 a6 b1 b2 b3 b4 b5 b6\n"
"mancala cat --out DIR A B > block.bits\n"
"mancala compare_legacy --out DIR --legacy FILE [--legacy-n 27]\n"
"mancala root_report --out DIR\n"
"mancala verify --out DIR\n"
"mancala reach --out DIR [--min-stones 43] [--threads 16] [--reach-dir DIR] [--verify-only]\n";}
inline int reach_main(int argc,char** argv){
    reach_v11::Config c;std::string out="table",dir;bool minimum_set=false;
    c.threads=std::min(16u,std::max(1u,std::thread::hardware_concurrency()));
    for(int i=2;i<argc;++i){std::string a=argv[i];auto next=[&](){require(i+1<argc,"missing value for "+a);return std::string(argv[++i]);};
        if(a=="--out")out=next();else if(a=="--reach-dir")dir=next();else if(a=="--min-stones"){c.minimum=bounded(next(),0,48);minimum_set=true;}
        else if(a=="--initial-stones-per-hole")c.initial=bounded(next(),1,4);else if(a=="--threads")c.threads=bounded(next(),1,16);
        else if(a=="--disk-limit-gb")c.disk_limit=U(bounded(next(),1,120))*1000000000ULL;
        else if(a=="--stop-after-layers")c.stop_after=number(next());else if(a=="--verify-only")c.verify_only=true;
        else throw std::runtime_error("unknown reach option: "+a);
    }
    if(!minimum_set)c.minimum=c.initial==4?43:0;
    require(c.minimum<=12*c.initial,"min-stones exceeds initial stone count");
    c.root=fs::absolute(dir.empty()?fs::path(out)/"reach":fs::path(dir)).lexically_normal();
    return reach_v11::Reach(c).run();
}
} // namespace mc
void signal_stop(int){mc::interrupted.store(true,std::memory_order_relaxed);}
int main(int argc,char**argv){using namespace mc;try{init();init_moves();endian_check();std::signal(SIGTERM,signal_stop);std::signal(SIGINT,signal_stop);if(argc<2||std::string(argv[1])=="--help"){usage();return argc<2?2:0;}std::string cmd=argv[1];if(cmd=="reach")return reach_main(argc,argv);SolveConfig cfg;cfg.threads=std::min(16u,std::max(1u,std::thread::hardware_concurrency()));std::string out="table",legacy;int ln=27;std::vector<std::string> args;for(int i=2;i<argc;++i){std::string a=argv[i];auto next=[&](){require(i+1<argc,"missing value for "+a);return std::string(argv[++i]);};if(a=="--out")out=next();else if(a=="--max-stones"&&cmd=="solve")cfg.n=bounded(next(),0,48);else if(a=="--threads"&&cmd=="solve")cfg.threads=bounded(next(),1,16);else if(a=="--raw"&&cmd=="solve")cfg.zipped=false;else if(a=="--zlib-level"&&cmd=="solve"){cfg.level=bounded(next(),0,9);cfg.zipped=true;}else if(a=="--cache-mb"&&cmd=="solve")cfg.cache=U(bounded(next(),0,8192))<<20;else if(a=="--disk-limit-gb"&&cmd=="solve")cfg.limit=U(bounded(next(),1,120))*1000000000ULL;else if(a=="--stop-after-blocks"&&cmd=="solve")cfg.stop_after=number(next());else if(a=="--legacy"&&cmd=="compare_legacy")legacy=next();else if(a=="--legacy-n"&&cmd=="compare_legacy")ln=bounded(next(),1,27);else{require(a.rfind("--",0)!=0,"unknown option: "+a);args.push_back(a);}}Store s(fs::absolute(out).lexically_normal());if(cmd=="solve"){require(args.empty(),"unexpected positional arguments");solve(s,cfg);return 0;}s.read_manifest();if(cmd=="query"){require(args.size()==12,"query needs 12 counts");Row a{},b{};for(int i=0;i<6;++i){a[i]=uint8_t(bounded(args[i],0,48));b[i]=uint8_t(bounded(args[i+6],0,48));}require(sum(a)+sum(b)<=48,"too many stones");query(s,a,b);}else if(cmd=="cat"){require(args.size()==2,"cat needs A B");int A=bounded(args[0],0,48),B=bounded(args[1],0,48);require(A+B<=48,"too many stones");auto raw=s.read({A,B});for(U off=0;off<raw.bytes();off+=1<<20){check_stop();std::cout.write(reinterpret_cast<const char*>(raw.ptr()+off),std::min<U>(1<<20,raw.bytes()-off));}require(bool(std::cout),"stdout write failed");}else if(cmd=="compare_legacy"){require(args.empty()&&!legacy.empty(),"compare_legacy requires --legacy FILE");return compare_legacy(s,legacy,ln);}else if(cmd=="root_report"){require(args.empty(),"unexpected positional arguments");root_report(s);}else if(cmd=="verify"){require(args.empty(),"unexpected positional arguments");U count=0;for(auto& [k,r]:s.records){s.read(k);count+=r.pos;}std::cout<<"verified_blocks="<<s.records.size()<<" positions="<<count<<" (committed blocks only)\n";}else throw std::runtime_error("unknown command: "+cmd);return 0;}catch(const mc::Stop&){std::cerr<<"STOPPED; committed blocks retained\n";return 75;}catch(const std::exception& e){std::cerr<<"ERROR: "<<e.what()<<"\n";return 2;}}
