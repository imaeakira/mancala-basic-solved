#pragma once
#include "../../solver/src/store.hpp"
#include <memory>
#include <cctype>

namespace mc::reach_refcompact {
// Test-only copy of the original solver reach.hpp. Only the storage and
// seed-list deduplication are changed. No win table is read or written here.
struct Config {
    int initial=4, minimum=-1, threads=16;
    U disk_limit=10000000000ULL, stop_after=0;
    fs::path root="table/reach";
    bool verify_only=false;
};
inline const std::string reach_header="n\tA\tB\tcount\tsha256\n";
inline const std::string counts_header="n\tcount\tterminal\n";
struct Entry {int n=0,a=0,b=0; U count=0; std::string sha;};
inline std::string entry_line(const Entry& e) {
    std::ostringstream s; s<<e.n<<'\t'<<e.a<<'\t'<<e.b<<'\t'<<e.count<<'\t'<<e.sha<<'\n'; return s.str();
}
inline Entry parse_entry(const std::string& line, int n) {
    Entry e; std::istringstream s(line); std::string extra;
    require(bool(s>>e.n>>e.a>>e.b>>e.count>>e.sha)&&!(s>>extra),"invalid reach manifest row");
    require(e.n==n&&e.a>=0&&e.a<=n&&e.b==n-e.a&&e.count>0&&e.count<=positions(e.a,e.b)&&
            e.sha.size()==64&&e.sha.find_first_not_of("0123456789abcdef")==std::string::npos&&entry_line(e)==line+'\n',"invalid reach entry");
    return e;
}
inline std::string read_text(const fs::path& p) {
    std::ifstream f(p,std::ios::binary); require(bool(f),"cannot open "+p.string());
    std::ostringstream s; s<<f.rdbuf(); require(!f.bad(),"read failed "+p.string()); return s.str();
}
inline fs::path block_path(const fs::path& dir,int a,int b) {return dir/(stem({a,b})+".refbits");}
inline constexpr size_t io_items=1<<17, grain=1<<13;
// Test-only storage adapter. Logical ID stream is still strictly increasing LE u64.
// On disk the set is stored as packed words, not a raw list. For seed files this
// removes duplicates before the original read_seeds step, which already dedups.
template<class F> void read_ids(const fs::path& p,U count,U bound,F consume,const std::string& expected_sha="") {
    U words=(bound+63)/64;
    require(fs::is_regular_file(p)&&fs::file_size(p)==words*8,"compact reference bitmap missing/length mismatch: "+p.string());
    std::ifstream f(p,std::ios::binary); require(bool(f),"cannot open "+p.string());
    std::vector<U> packed(io_items),buf;buf.reserve(io_items);SHA256 sha;U seen=0;
    auto flush=[&]{if(buf.empty())return;if(!expected_sha.empty())sha.update(buf.data(),buf.size()*8);consume(buf,buf.size());seen+=buf.size();buf.clear();};
    for(U offset=0;offset<words;){check_stop();size_t len=std::min<U>(packed.size(),words-offset);f.read(reinterpret_cast<char*>(packed.data()),len*8);require(U(f.gcount())==len*8,"short reference bitmap");
        for(size_t j=0;j<len;++j){U bits=packed[j];while(bits){U id=(offset+j)*64+__builtin_ctzll(bits);bits&=bits-1;if(id>=bound)throw std::runtime_error("nonzero reference bitmap padding");buf.push_back(id);if(buf.size()==io_items)flush();}}
        offset+=len;
    }
    flush();require(seen==count&&f.peek()==EOF&&!f.bad(),"reference count/trailing bytes mismatch");
    if(!expected_sha.empty())require(sha.finish()==expected_sha,"logical reference u64 SHA mismatch");
}
inline void write_bitmap(const fs::path& p,const Raw& bitmap){
    std::ofstream f(p,std::ios::binary|std::ios::trunc);require(bool(f),"create compact reference bitmap");U bytes=bitmap.words.size()*8;
    auto ptr=reinterpret_cast<const char*>(bitmap.words.data());for(U off=0;off<bytes;off+=1<<20){check_stop();U len=std::min<U>(1<<20,bytes-off);f.write(ptr+off,len);require(bool(f),"compact reference bitmap write");}f.close();require(bool(f),"compact reference bitmap close");sync_path(p);
}
// Paged bit set. Only reached pages are allocated, but its worst-case space
// is one bit per ID (plus the final partial page and a pointer per page).
class PagedBits {
    static constexpr U words_per_page=512, bits_per_page=64*words_per_page;
    struct Page {std::array<std::atomic<U>,words_per_page> w;Page(){for(auto& x:w)x.store(0,std::memory_order_relaxed);}};
    U size_,pages_; std::unique_ptr<std::atomic<Page*>[]> pages_data;
public:
    explicit PagedBits(U size):size_(size),pages_((size+bits_per_page-1)/bits_per_page),pages_data(new std::atomic<Page*>[pages_]) {
        for(U j=0;j<pages_;++j)pages_data[j].store(nullptr,std::memory_order_relaxed);
    }
    ~PagedBits(){for(U j=0;j<pages_;++j)delete pages_data[j].load(std::memory_order_relaxed);}
    PagedBits(const PagedBits&)=delete;PagedBits& operator=(const PagedBits&)=delete;
    bool insert(U id) {
        if(id>=size_)throw std::runtime_error("internal reach ID out of range");
        auto& slot=pages_data[id/bits_per_page];Page* p=slot.load(std::memory_order_acquire);
        if(!p){auto candidate=std::make_unique<Page>();if(slot.compare_exchange_strong(p,candidate.get(),std::memory_order_acq_rel,std::memory_order_acquire))p=candidate.release();}
        U mask=U(1)<<(id&63);return !(p->w[(id/64)%words_per_page].fetch_or(mask,std::memory_order_relaxed)&mask);
    }
    template<class F> void scan(F emit) const {
        for(U j=0;j<pages_;++j){if((j&255)==0)check_stop();auto p=pages_data[j].load(std::memory_order_relaxed);if(!p)continue;
            for(U k=0;k<words_per_page;++k){U x=p->w[k].load(std::memory_order_relaxed);while(x){U id=j*bits_per_page+k*64+__builtin_ctzll(x);if(id>=size_)throw std::runtime_error("invalid reach tail bit");emit(id);x&=x-1;}}
        }
    }
};
static_assert(sizeof(std::atomic<U>)==8&&std::atomic<U>::is_always_lock_free,"64-bit atomic required");
using Chunks=std::vector<std::vector<U>>;
inline U chunk_count(const Chunks& chunks){U count=0;for(const auto& c:chunks)count+=c.size();return count;}
inline void append_chunks(Chunks& dst,Chunks& src){for(auto& c:src)if(!c.empty())dst.emplace_back(std::move(c));}
struct Intra {
    std::vector<std::array<W,6>> move;
    explicit Intra(int m,Pool& pool) {
        Rows rows(m);move.resize(rows.a.size());
        pool.run(move.size(),256,[&](size_t lo,size_t hi){for(size_t r=lo;r<hi;++r){auto& t=move[r];t.fill(UINT32_MAX);const auto& a=rows.a[r];for(int i=0;i<6;++i)if(a[i]&&i+a[i]<=5){Row x=a;x[i]=0;x=plus(x,deltas[i][a[i]].a);t[i]=rank(x,m);}}});
    }
};
struct Budget {
    U used=0,peak=0,limit;
    explicit Budget(U cap):limit(cap){}
    void add(U bytes){require(used<=limit&&bytes<=limit-used,"reach disk limit exceeded (completed layers retained)");used+=bytes;peak=std::max(peak,used);}
    void subtract(U bytes){require(bytes<=used,"internal reach budget underflow");used-=bytes;}
};
struct Layer {int n;std::vector<Entry> entries;U total=0,terminal=0;};
inline void add_entry(Layer& l,Entry e){l.total+=e.count;if(!e.a||!e.b)l.terminal+=e.count;l.entries.push_back(std::move(e));}
inline std::string layer_text(const Layer& l){std::string s=reach_header;for(const auto& e:l.entries)s+=entry_line(e);return s;}
class Reach {
    Config cfg;Pool pool;Budget disk;std::map<int,Layer> done;
    fs::path work,seed_dir,stage;int top;Clock::time_point started=Clock::now();
    fs::path layer_path(int n)const{return cfg.root/("n"+two(n));}
    fs::path seed_path(int a)const{return seed_dir/("a"+two(a)+".seedbits");}
    std::string identity()const{return "mancala-reach-refcompact-v1.1\ninitial-stones-per-hole="+std::to_string(cfg.initial)+"\n";}
    std::string manifest_text()const{std::string s=reach_header;for(const auto& [n,l]:done)for(const auto& e:l.entries)s+=entry_line(e);return s;}
    std::string counts_text()const{std::ostringstream s;s<<counts_header;for(const auto& [n,l]:done)s<<n<<'\t'<<l.total<<'\t'<<l.terminal<<'\n';return s.str();}
    void publish_reports(){atomic_text(cfg.root/"manifest.tsv",manifest_text());atomic_text(cfg.root/"layer_counts.tsv",counts_text());}
    void progress(int n,int pair_a,U count,const std::string& stage_name) {
        std::ostringstream s;s<<"{\n  \"layer\": "<<n<<",\n  \"pair_A\": "<<pair_a<<",\n  \"stage\": \""<<stage_name<<"\",\n  \"layer_positions_so_far\": "<<count<<",\n  \"completed_layers\": "<<done.size()<<",\n  \"data_and_seed_bytes\": "<<disk.used<<",\n  \"peak_data_and_seed_bytes\": "<<disk.peak<<",\n  \"session_seconds\": "<<seconds(started)<<"\n}\n";
        atomic_text(cfg.root/"progress.json",s.str());
    }
    void read_completed() {
        bool gap=false;
        for(int n=top;n>=0;--n){auto dir=layer_path(n);if(!fs::exists(dir)){gap=true;continue;}require(!gap&&fs::is_directory(dir),"missing intermediate reach layer");
            std::ifstream f(dir/".complete.tsv");std::string line;require(bool(std::getline(f,line))&&line+'\n'==reach_header,"missing/bad reach layer commit: "+dir.string());
            Layer l{n,{},0,0};int prev=-1;std::set<fs::path> allowed{dir/".complete.tsv"};
            while(std::getline(f,line)){auto e=parse_entry(line,n);require(e.a>prev,"reach commit order/duplicate");prev=e.a;auto p=block_path(dir,e.a,e.b);allowed.insert(p);read_ids(p,e.count,positions(e.a,e.b),[](const auto&,size_t){},e.sha);disk.add(fs::file_size(p));add_entry(l,std::move(e));}
            require(f.eof()&&!f.bad(),"reach commit read error");for(const auto& e:fs::directory_iterator(dir))require(allowed.count(e.path()),"unexpected reach layer file: "+e.path().string());
            done.emplace(n,std::move(l));
        }
        // A published manifest may lag a newly renamed layer but must never
        // mention a missing/conflicting committed block.
        if(fs::exists(cfg.root/"manifest.tsv")){
            std::ifstream f(cfg.root/"manifest.tsv");std::string line;require(bool(std::getline(f,line))&&line+'\n'==reach_header,"bad published reach manifest");std::set<std::string> rows;for(const auto& [n,l]:done)for(const auto& e:l.entries)rows.insert(entry_line(e));
            int pn=-1,pa=-1;while(std::getline(f,line)){std::istringstream s(line);int n;require(bool(s>>n)&&n>=0&&n<=top,"bad published reach layer");auto e=parse_entry(line,n);require(n>pn||(n==pn&&e.a>pa),"published reach manifest order/duplicate");pn=n;pa=e.a;require(rows.count(line+'\n'),"published reach manifest references missing/conflicting committed block");}require(f.eof()&&!f.bad(),"published reach manifest read failure");
        }
    }
    // The original child enumeration is unchanged. Accumulate unique seed bits
    // for this layer instead of writing the unbounded duplicate seed lists.
    std::vector<U> make_seeds(int n) {
        std::vector<U> counts(n+1);std::vector<std::unique_ptr<Raw>> files(n+1);
        auto write=[&](int a,const U* ids,size_t len){if(!len)return;auto& f=files[a];if(!f)f=std::make_unique<Raw>(positions(a,n-a));for(size_t j=0;j<len;++j){U id=ids[j];if(id>=f->bits)throw std::runtime_error("compact seed out of range");if(!f->get(id)){f->set(id);++counts[a];}}};
        if(n==top){Row r{};r.fill(uint8_t(cfg.initial));int a=6*cfg.initial;U id=U(rank(r,a))*nr(a)+rank(r,a);write(a,&id,1);}
        for(int source=n+1;source<=std::min(top,n+7);++source){
            const auto& l=done.at(source);int drop=source-n;
            for(const auto& e:l.entries){if(!e.a||!e.b)continue;check_stop();Rows a(e.a),b(e.b);W nb=nr(e.b);
                read_ids(block_path(layer_path(source),e.a,e.b),e.count,positions(e.a,e.b),[&](const std::vector<U>& buf,size_t len){
                    size_t nt=(len+grain-1)/grain;std::vector<std::vector<std::vector<U>>> out(nt,std::vector<std::vector<U>>(n+1));
                    pool.run(nt,1,[&](size_t lo,size_t hi){for(size_t t=lo;t<hi;++t){auto& dest=out[t];for(size_t j=t*grain;j<std::min(len,(t+1)*grain);++j){U id=buf[j];const Row& aa=a.a[id/nb];const Row& bb=b.a[id%nb];for(int i=0;i<6;++i){int k=aa[i];if(!k)continue;const auto& d=deltas[i][k];if(d.goals!=drop)continue;Row x=aa;x[i]=0;x=plus(x,d.a);Row y=plus(bb,d.b);int B=e.b+d.add,A=n-B;W rx=rank(x,A),ry=rank(y,B);if(d.same)dest[A].push_back(U(rx)*nr(B)+ry);else dest[B].push_back(U(ry)*nr(A)+rx);}}}});
                    for(auto& t:out)for(int a2=0;a2<=n;++a2)write(a2,t[a2].data(),t[a2].size());
                });
            }
        }
        for(int a=0;a<=n;++a)if(files[a]){disk.add(files[a]->words.size()*8);write_bitmap(seed_path(a),*files[a]);files[a].reset();}
        return counts;
    }
    // Same ascending scan and logical u64 SHA as original, but save packed bits.
    Entry emit_block(int n,int a,const PagedBits& bits,U expected) {
        int b=n-a;Entry e{n,a,b,0,{}};auto p=block_path(stage,a,b);Raw bitmap(positions(a,b));
        std::vector<U> buf;buf.reserve(io_items);SHA256 sha;
        auto flush=[&]{if(buf.empty())return;check_stop();sha.update(buf.data(),buf.size()*8);e.count+=buf.size();buf.clear();};
        bits.scan([&](U id){bitmap.set(id);buf.push_back(id);if(buf.size()==io_items)flush();});flush();require(e.count==expected&&e.count>0,"reach output count mismatch");disk.add(bitmap.words.size()*8);write_bitmap(p,bitmap);e.sha=sha.finish();return e;
    }
    void solve_pair(Layer& l,int a,const std::vector<U>& seeds) {
        int b=l.n-a;if(!seeds[a]&&(a==b||!seeds[b]))return;
        PagedBits x(positions(a,b));std::unique_ptr<PagedBits> y;if(a!=b)y=std::make_unique<PagedBits>(positions(b,a));
        constexpr U flag=U(1)<<63;Chunks front;std::array<U,2> totals{};
        auto read_seeds=[&](int side,int A,PagedBits& bits){if(!seeds[A])return;read_ids(seed_path(A),seeds[A],positions(A,l.n-A),[&](const std::vector<U>& buf,size_t len){
                size_t nt=(len+grain-1)/grain;Chunks next(nt);pool.run(nt,1,[&](size_t lo,size_t hi){for(size_t t=lo;t<hi;++t){auto& out=next[t];for(size_t j=t*grain;j<std::min(len,(t+1)*grain);++j){U id=buf[j];if(bits.insert(id))out.push_back(id|(side?flag:0));}}});totals[side]+=chunk_count(next);append_chunks(front,next);
            });U bytes=fs::file_size(seed_path(A));fs::remove(seed_path(A));disk.subtract(bytes);};
        read_seeds(0,a,x);if(y)read_seeds(1,b,*y);
        // Terminal blocks are included, but never expanded.
        if(a&&b){Intra ia(a,pool);std::unique_ptr<Intra> ib;if(y)ib=std::make_unique<Intra>(b,pool);W na=nr(a),nb=nr(b);U rounds=0;
            while(!front.empty()){
                check_stop();struct Task {size_t chunk,lo,hi;};std::vector<Task> tasks;for(size_t c=0;c<front.size();++c)for(size_t j=0;j<front[c].size();j+=grain)tasks.push_back({c,j,std::min(j+grain,front[c].size())});
                Chunks next(tasks.size());pool.run(tasks.size(),1,[&](size_t lo,size_t hi){for(size_t t=lo;t<hi;++t){auto& task=tasks[t];const auto& src=front[task.chunk];auto& out=next[t];for(size_t j=task.lo;j<task.hi;++j){U code=src[j],id=code&~flag;bool side=bool(code&flag);W cols=side?na:nb, row=W(id/cols),col=W(id%cols);const auto& m=(side?*ib:ia).move[row];PagedBits& dst=(y&&!side)?*y:x;U dst_stride=side?nb:na;U dst_flag=(y&&!side)?flag:0;
                            for(W child:m)if(child!=UINT32_MAX){U cid=U(col)*dst_stride+child;if(dst.insert(cid))out.push_back(cid|dst_flag);}
                        }}});
                front.clear();for(auto& c:next){if(c.empty())continue;for(U id:c)++totals[bool(id&flag)];front.emplace_back(std::move(c));}
                if((++rounds%8)==0)progress(l.n,a,l.total+totals[0]+totals[1],"closure");
            }
        }
        if(totals[0])add_entry(l,emit_block(l.n,a,x,totals[0]));
        if(y&&totals[1])add_entry(l,emit_block(l.n,b,*y,totals[1]));
    }
    void run_layer(int n) {
        auto t=Clock::now();fs::create_directories(seed_dir);fs::create_directories(stage);progress(n,-1,0,"seeds");auto seeds=make_seeds(n);U seed_total=std::accumulate(seeds.begin(),seeds.end(),U(0));
        Layer l{n,{},0,0};for(int a=0;a<=n/2;++a){check_stop();if(!seeds[a]&&!seeds[n-a])continue;solve_pair(l,a,seeds);progress(n,a,l.total,"pairs");std::cout<<"reach_pair n="<<n<<" A="<<a<<" B="<<n-a<<" layer_count="<<l.total<<" seconds="<<seconds(t)<<std::endl;}
        std::sort(l.entries.begin(),l.entries.end(),[](const auto& a,const auto& b){return a.a<b.a;});require(fs::is_empty(seed_dir),"unconsumed reach seeds");
        // The directory itself is the atomic commit: all files and the
        // journal are durable before rename. There is no half-published layer.
        atomic_text(stage/".complete.tsv",layer_text(l));sync_path(stage,true);check_stop();fs::rename(stage,layer_path(n));sync_path(cfg.root,true);sync_path(work,true);
        done.emplace(n,std::move(l));publish_reports();fs::remove_all(work);progress(n,-1,done.at(n).total,"committed");
        const auto& r=done.at(n);std::cout<<"reach_layer n="<<n<<" count="<<r.total<<" terminal="<<r.terminal<<" seeds="<<seed_total<<" seconds="<<seconds(t)<<std::endl;
    }
    bool report_reference() const {
        static const std::array<U,6> expected{192894462,15524858,548625,12635,343,12};bool ok=true;
        for(const auto& [n,l]:done){std::cout<<"reach_count n="<<n<<" count="<<l.total<<" terminal="<<l.terminal;
            if(cfg.initial==4&&n>=43){U want=expected[n-43],term=n==43?262:0;bool match=l.total==want&&l.terminal==term;ok&=match;std::cout<<" expected="<<want<<" expected_terminal="<<term<<" "<<(match?"MATCH":"MISMATCH");}std::cout<<'\n';}
        return ok;
    }
public:
    explicit Reach(Config c):cfg(std::move(c)),pool(cfg.threads),disk(cfg.disk_limit),work(cfg.root/".work"),seed_dir(work/"seeds"),stage(work/"layer"),top(12*cfg.initial){}
    int run(){
        if(cfg.verify_only)require(fs::is_directory(cfg.root),"reach directory missing");else fs::create_directories(cfg.root);
        Lock lock(cfg.root/".lock");auto marker=cfg.root/".format";
        if(!fs::exists(marker)){require(!cfg.verify_only,"reach format marker missing");for(const auto& e:fs::directory_iterator(cfg.root))require(e.path().filename()==".lock"||e.path().filename()==".format.tmp","existing reach data without format marker");atomic_text(marker,identity());}
        require(read_text(marker)==identity(),"reach initial position/format mismatch; use another directory");
        // Reject an output for a different root or unknown public layer.
        for(const auto& e:fs::directory_iterator(cfg.root)){auto s=e.path().filename().string();if(s.size()==3&&s[0]=='n'&&std::isdigit(static_cast<unsigned char>(s[1]))&&std::isdigit(static_cast<unsigned char>(s[2])))require(std::stoi(s.substr(1))<=top,"unexpected reach layer");}
        read_completed();
        if(cfg.verify_only){require(done.count(cfg.minimum)>0,"requested reach layer not committed");require(read_text(cfg.root/"manifest.tsv")==manifest_text()&&read_text(cfg.root/"layer_counts.tsv")==counts_text(),"reach report is stale; rerun reach to rebuild");return report_reference()?0:1;}
        // Only this private directory is scratch. A process kill cannot leave
        // an uncommitted public nXX directory.
        fs::remove_all(work);publish_reports();U fresh=0;
        for(int n=top;n>=cfg.minimum;--n){if(done.count(n)){std::cout<<"reach_skip n="<<n<<" count="<<done.at(n).total<<std::endl;continue;}run_layer(n);if(cfg.stop_after&&++fresh>=cfg.stop_after)throw Stop{};}
        progress(done.begin()->first,-1,done.begin()->second.total,"complete");return report_reference()?0:1;
    }
};
} // namespace mc::reach_refcompact
