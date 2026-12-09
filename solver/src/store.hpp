#pragma once
#include "core.hpp"
#include "sha256.hpp"
#include <filesystem>
#include <fstream>
#include <set>
#include <cerrno>
#include <fcntl.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>
#include <zlib.h>
namespace mc {
namespace fs=std::filesystem;
using Key=std::pair<int,int>;
inline std::string two(int n){std::string s=std::to_string(n);return n<10?"0"+s:s;}
inline std::string stem(Key k){return "A"+two(k.first)+"_B"+two(k.second);}
inline std::string header="n\tA\tB\tpositions\twins\tbytes\tsha256\n";
struct Record{Key k;U pos=0,wins=0,bytes=0,stored=0;std::string sha;bool zipped=false;double sec=0;};
inline std::string line(const Record& r){std::ostringstream o;o<<r.k.first+r.k.second<<'\t'<<r.k.first<<'\t'<<r.k.second<<'\t'<<r.pos<<'\t'<<r.wins<<'\t'<<r.bytes<<'\t'<<r.sha;return o.str();}
inline Record parse(std::string s,bool internal){std::istringstream i(s);Record r;int n;require(bool(i>>n>>r.k.first>>r.k.second>>r.pos>>r.wins>>r.bytes>>r.sha),"bad manifest row: "+s);auto [a,b]=r.k;require(a>=0&&b>=0&&a+b<=48&&n==a+b&&r.pos==positions(a,b)&&r.bytes==nbytes(r.pos)&&r.wins<=r.pos&&r.sha.size()==64&&r.sha.find_first_not_of("0123456789abcdef")==std::string::npos,"invalid manifest row: "+s);if(internal){int z;require(bool(i>>z>>r.stored>>r.sec)&&(z==0||z==1)&&r.stored>0&&r.sec>=0,"bad record: "+s);r.zipped=z;}std::string extra;require(!(i>>extra),"extra manifest fields");return r;}
inline void sync_path(const fs::path& p,bool dir=false){int fd=open(p.c_str(),O_RDONLY|(dir?O_DIRECTORY:0));require(fd>=0,"sync open: "+p.string());int rc=fsync(fd);close(fd);require(rc==0,"fsync: "+p.string());}
inline void publish(const fs::path& tmp,const fs::path& dst){sync_path(tmp);fs::rename(tmp,dst);sync_path(dst.parent_path(),true);}
inline void atomic_text(const fs::path& p,const std::string& s){auto t=p;t+=".tmp";{std::ofstream o(t,std::ios::binary|std::ios::trunc);o<<s;o.close();require(bool(o),"write: "+t.string());}publish(t,p);}
inline std::string hash(const Raw& r){SHA256 s;for(U i=0;i<r.bytes();i+=1<<20){check_stop();s.update(r.ptr()+i,std::min<U>(1<<20,r.bytes()-i));}return s.finish();}
inline U count_wins(const Raw& r){U n=0;for(U v:r.words)n+=__builtin_popcountll(v);return n;}
inline void check_tail(const Raw& r){if(r.bits%8)require((r.ptr()[r.bytes()-1]>>(r.bits%8))==0,"nonzero padding bits");}
struct ZStream{z_stream z{};bool enc;explicit ZStream(bool e,int level=1):enc(e){require((enc?deflateInit(&z,level):inflateInit(&z))==Z_OK,"zlib init");}~ZStream(){if(enc)deflateEnd(&z);else inflateEnd(&z);}};
inline Raw load_raw(const fs::path& p,bool zipped,U bits){Raw r(bits);std::ifstream f(p,std::ios::binary);require(bool(f),"cannot open "+p.string());if(!zipped){for(U off=0;off<r.bytes();off+=1<<20){check_stop();auto n=std::min<U>(1<<20,r.bytes()-off);f.read(reinterpret_cast<char*>(r.ptr()+off),n);require(U(f.gcount())==n,"short block "+p.string());}require(f.peek()==EOF&&!f.bad(),"extra block bytes "+p.string());}else{ZStream zs(false);auto& z=zs.z;std::vector<uint8_t> in(1<<20);uint8_t extra=0;U off=0;int rc=Z_OK;while(rc!=Z_STREAM_END){check_stop();if(!z.avail_in){f.read(reinterpret_cast<char*>(in.data()),in.size());auto n=f.gcount();require(n>0&&!f.bad(),"truncated zlib "+p.string());z.next_in=in.data();z.avail_in=unsigned(n);}auto n=std::min<U>(1<<20,r.bytes()-off);z.next_out=n?r.ptr()+off:&extra;z.avail_out=unsigned(n?n:1);auto before=z.avail_out;rc=inflate(&z,Z_NO_FLUSH);require(rc==Z_OK||rc==Z_STREAM_END,"invalid zlib "+p.string());U produced=before-z.avail_out;require(produced<=n,"extra decompressed data");off+=produced;}require(off==r.bytes()&&!z.avail_in&&f.peek()==EOF&&!f.bad(),"zlib length/trailing bytes "+p.string());}check_tail(r);return r;}
struct Lock{int fd=-1;explicit Lock(const fs::path& p){fd=open(p.c_str(),O_CREAT|O_RDWR,0600);require(fd>=0,"lock open failed");if(flock(fd,LOCK_EX|LOCK_NB)){close(fd);fd=-1;throw std::runtime_error("output directory already locked");}}~Lock(){if(fd>=0)close(fd);}};
class Store{
 public:fs::path root;std::map<Key,Record> records;U used=0,limit=120000000000ULL;static constexpr U reserve=64ULL<<20;
 explicit Store(fs::path p):root(std::move(p)){}
 fs::path path(Key k,bool z)const{return root/"blocks"/("n"+two(k.first+k.second))/(stem(k)+(z?".bits.z":".bits"));}
 fs::path recordpath(Key k)const{return root/"state"/(stem(k)+".rec");}
 bool has(Key k)const{return records.count(k);}
 void validate_file(Record& r,bool internal){auto p=path(r.k,false),q=path(r.k,true);bool a=fs::is_regular_file(p),b=fs::is_regular_file(q);require(a!=b,"missing or duplicate block: "+stem(r.k));if(internal)require(r.zipped==b&&r.stored==fs::file_size(b?q:p),"stored size mismatch: "+stem(r.k));else{r.zipped=b;r.stored=fs::file_size(b?q:p);}if(!r.zipped)require(r.stored==r.bytes,"raw size mismatch: "+stem(r.k));}
 void read_manifest(){std::ifstream f(root/"manifest.tsv");require(bool(f),"manifest missing");std::string s;require(bool(std::getline(f,s))&&s+'\n'==header,"manifest header mismatch");int pn=-1,pa=-1;while(std::getline(f,s)){auto r=parse(s,false);int n=r.k.first+r.k.second;require(n>pn||(n==pn&&r.k.first>pa),"manifest order/duplicate");pn=n;pa=r.k.first;validate_file(r,false);records.emplace(r.k,r);}require(f.eof()&&!f.bad(),"manifest read failed");}
 void resume(){fs::create_directories(root/"state");fs::create_directories(root/"blocks");auto marker=root/"state"/"format";if(!fs::exists(marker)){require(!fs::exists(root/"manifest.tsv"),"existing manifest without solver journal: use a new output directory");require(fs::is_empty(root/"blocks"),"existing blocks without solver journal");atomic_text(marker,"mancala-solver-r1 format-v1\n");}else{std::ifstream f(marker);std::string s;require(bool(std::getline(f,s))&&s=="mancala-solver-r1 format-v1","unknown journal format");}
 for(auto& e:fs::directory_iterator(root/"state")){if(e.path().extension()==".tmp"){fs::remove(e.path());continue;}if(e.path().extension()!=".rec")continue;std::ifstream f(e.path());std::string s,extra;require(bool(std::getline(f,s))&&!std::getline(f,extra)&&f.eof(),"bad journal file");auto r=parse(s,true);require(e.path()==recordpath(r.k)&&!has(r.k),"journal name/duplicate");validate_file(r,true);records.emplace(r.k,r);used+=r.stored;}
 // A syntactically valid old manifest is a lower bound on committed records.
 // A missing record behind a published manifest cannot result from our commit order;
 // do not silently delete a previously published block if the journal was lost.
 if(fs::exists(root/"manifest.tsv")){std::ifstream f(root/"manifest.tsv");require(bool(f),"cannot read existing manifest");std::string text;std::vector<Record> published;bool valid=bool(std::getline(f,text))&&text+'\n'==header;while(valid&&std::getline(f,text)){try{published.push_back(parse(text,false));}catch(const std::runtime_error&){valid=false;}}require(!f.bad(),"existing manifest read error");if(valid)for(const auto& r:published){auto it=records.find(r.k);require(it!=records.end()&&line(it->second)==line(r),"published manifest has missing/conflicting journal record: "+stem(r.k));}}
 // Only remove known solver block names without a committed record, never arbitrary files.
 std::map<fs::path,std::pair<Key,bool>> allowed;for(int A=0;A<=48;++A)for(int B=0;B<=48-A;++B)for(bool z:{false,true}){Key k{A,B};auto p=path(k,z);allowed.emplace(p,std::make_pair(k,false));p+=".tmp";allowed.emplace(p,std::make_pair(k,true));}
 for(auto& d:fs::directory_iterator(root/"blocks")){require(d.is_directory(),"unexpected blocks entry");for(auto& e:fs::directory_iterator(d.path())){auto i=allowed.find(e.path());require(i!=allowed.end(),"unexpected block file: "+e.path().string());if(i->second.second||!has(i->second.first))fs::remove(e.path());}}
 require(used<=limit&&reserve<=limit-used,"disk limit already exceeded");write_manifest();}
 void write_manifest(){std::ostringstream o,t;o<<header;t<<"n\tA\tB\tpositions\twins\tseconds_allocated\tstored_bytes\n";for(int n=0;n<=48;++n)for(int a=0;a<=n;++a){auto i=records.find({a,n-a});if(i==records.end())continue;const auto& r=i->second;o<<line(r)<<'\n';t<<n<<'\t'<<a<<'\t'<<n-a<<'\t'<<r.pos<<'\t'<<r.wins<<'\t'<<std::fixed<<std::setprecision(6)<<r.sec<<'\t'<<r.stored<<'\n';}atomic_text(root/"manifest.tsv",o.str());atomic_text(root/"timings.tsv",t.str());}
 Raw read(Key k,bool verify=true)const{auto i=records.find(k);require(i!=records.end(),"block not committed: "+stem(k));const auto& r=i->second;auto raw=load_raw(path(k,r.zipped),r.zipped,r.pos);if(verify)require(hash(raw)==r.sha&&count_wins(raw)==r.wins,"block hash/wins mismatch: "+stem(k));return raw;}
 Matrix matrix(Key k,Pool& pool,bool trans=false)const{Matrix m;{auto raw=read(k);m=unpack(raw,nr(k.first),nr(k.second),pool);}if(trans)return transpose(m,pool);return m;}
 Record commit(Key k,const Raw& r,bool zipped,int level,double sec){auto started=Clock::now();check_stop();require(!has(k)&&r.bits==positions(k.first,k.second),"invalid commit");check_tail(r);auto p=path(k,zipped);fs::create_directories(p.parent_path());sync_path(p.parent_path().parent_path(),true);auto tmp=p;tmp+=".tmp";require(!fs::exists(p)&&!fs::exists(path(k,!zipped)),"orphan output");Record rec{k,r.bits,count_wins(r),r.bytes(),0,hash(r),zipped,sec};try{std::ofstream o(tmp,std::ios::binary|std::ios::trunc);require(bool(o),"cannot create "+tmp.string());auto write=[&](const uint8_t* data,size_t n){check_stop();require(used+reserve+rec.stored+n<=limit,"disk budget would be exceeded; no block committed");o.write(reinterpret_cast<const char*>(data),n);require(bool(o),"block write failed");rec.stored+=n;};if(!zipped){for(U off=0;off<r.bytes();off+=1<<20)write(r.ptr()+off,std::min<U>(1<<20,r.bytes()-off));}else{ZStream zs(true,level);auto& z=zs.z;std::vector<uint8_t> out(1<<20);U off=0;int rc;do{check_stop();if(!z.avail_in&&off<r.bytes()){U n=std::min<U>(1<<20,r.bytes()-off);z.next_in=const_cast<uint8_t*>(r.ptr()+off);z.avail_in=unsigned(n);off+=n;}z.next_out=out.data();z.avail_out=unsigned(out.size());rc=deflate(&z,off==r.bytes()?Z_FINISH:Z_NO_FLUSH);require(rc==Z_OK||rc==Z_STREAM_END,"deflate error");write(out.data(),out.size()-z.avail_out);}while(rc!=Z_STREAM_END);}o.close();require(bool(o),"close failed");publish(tmp,p);
 rec.sec+=seconds(started);std::ostringstream recstr;recstr<<line(rec)<<'\t'<<zipped<<'\t'<<rec.stored<<'\t'<<std::setprecision(12)<<rec.sec<<'\n';atomic_text(recordpath(k),recstr.str());records.emplace(k,rec);used+=rec.stored;write_manifest();return rec;}catch(...){std::error_code ec;fs::remove(tmp,ec);throw;}}
};
} // namespace mc
