#pragma once
#include "../../solver/src/store.hpp"
namespace r42 {
using namespace mc;
inline std::string readtext(const fs::path& p){std::ifstream f(p,std::ios::binary);require(bool(f),"open "+p.string());std::ostringstream s;s<<f.rdbuf();require(!f.bad(),"read "+p.string());return s.str();}
inline bool is_sha(const std::string& s){return s.size()==64&&s.find_first_not_of("0123456789abcdef")==std::string::npos;}
inline void exact(std::istream& f,void* p,size_t n){f.read(static_cast<char*>(p),n);require(size_t(f.gcount())==n&&!f.bad(),"short read");}
inline void endfile(std::istream& f){require(f.peek()==EOF&&!f.bad(),"trailing bytes or read error");}
inline U pop(const uint8_t* p,size_t n){U v=0;for(size_t i=0;i<n;++i)v+=__builtin_popcount(unsigned(p[i]));return v;}
inline std::string hex64(U x){std::ostringstream s;s<<std::hex<<std::setw(16)<<std::setfill('0')<<x;return s.str();}
inline U mix(U z){z+=0x9e3779b97f4a7c15ULL;z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
inline fs::path block(const fs::path& root,int a,int b){return root/("n"+two(a+b))/stem({a,b});}
struct WebRecord{int n,a,b;std::string kind;U pos,count,wins,chunks,bytes;std::string source_sha,reach_sha;};
// run.py generates a strict index from manifest.json. The binary also checks every block as it reads it.
struct Web{
 fs::path root;std::map<Key,WebRecord> records;std::string identity="none";
 Web(const fs::path& root_,const fs::path& index):root(root_){if(root.empty())return;require(!index.empty(),"use run.py with --web-data");auto data=readtext(index);SHA256 h;h.update(data.data(),data.size());identity=h.finish();std::istringstream f(data);std::string line;require(bool(std::getline(f,line))&&line=="n A B kind positions count published_wins chunks dat_bytes source_sha256 reach_sha256","web index header");while(std::getline(f,line)){WebRecord r{};std::string extra;std::istringstream s(line);require(bool(s>>r.n>>r.a>>r.b>>r.kind>>r.pos>>r.count>>r.wins>>r.chunks>>r.bytes>>r.source_sha>>r.reach_sha)&&!(s>>extra),"bad web index record");require(r.a>=0&&r.b>=0&&r.n==r.a+r.b&&r.n<=48&&r.pos==positions(r.a,r.b)&&r.wins<=r.count&&r.count<=r.pos&&is_sha(r.source_sha),"bad web dimensions");require(r.kind=="dense"||r.kind=="sparse","bad web kind");if(r.kind=="dense")require(r.count==r.pos&&r.chunks==(r.pos+524287)/524288&&r.reach_sha=="-","bad dense metadata");else require(r.chunks==(r.count+4095)/4096&&(r.count?is_sha(r.reach_sha):r.reach_sha=="-"),"bad sparse metadata");require((r.chunks>0)==(r.bytes>0)&&records.emplace(Key{r.a,r.b},r).second,"duplicate/empty web record");}}
 bool enabled()const{return !root.empty();}
 const WebRecord& get(int a,int b)const{auto i=records.find({a,b});require(i!=records.end(),"missing web block "+stem({a,b}));return i->second;}
 struct Reader{
  WebRecord r;std::ifstream dat;std::vector<U> idx;U next=0;std::vector<uint8_t> compressed;
  Reader(const Web& w,int a,int b):r(w.get(a,b)){if(!r.chunks)return;auto base=block(w.root,a,b);auto ip=base;ip+=".idx";auto dp=base;dp+=".dat";U size=(r.kind=="dense"?r.chunks+1:2*r.chunks+1);require(fs::file_size(ip)==size*8&&fs::file_size(dp)==r.bytes,"web file size mismatch: "+base.string());idx.resize(size);std::ifstream f(ip,std::ios::binary);require(bool(f),"open idx");exact(f,idx.data(),size*8);endfile(f);dat.open(dp,std::ios::binary);require(bool(dat),"open dat");require(offset(0)==0&&idx.back()==r.bytes,"web offset endpoints");for(U i=0;i<r.chunks;++i){require(offset(i)<offset(i+1)&&offset(i+1)-offset(i)<=131072,"web chunk offset/size");if(r.kind=="sparse")require(idx[2*i]<r.pos&&(!i||idx[2*i-2]<idx[2*i]),"web sparse first order");}}
  U offset(U c)const{return r.kind=="dense"?idx[c]:(c==r.chunks?idx.back():idx[2*c+1]);}
  std::vector<uint8_t> chunk(U bytes){require(next<r.chunks&&bytes>0&&bytes<=65536,"invalid web chunk request");compressed.resize(offset(next+1)-offset(next));exact(dat,compressed.data(),compressed.size());std::vector<uint8_t> out(bytes);z_stream z{};require(inflateInit2(&z,-MAX_WBITS)==Z_OK,"inflate init");z.next_in=compressed.data();z.avail_in=compressed.size();z.next_out=out.data();z.avail_out=out.size();int rc=inflate(&z,Z_FINISH);bool ok=rc==Z_STREAM_END&&z.avail_in==0&&z.total_out==bytes;inflateEnd(&z);require(ok,"invalid raw deflate chunk");++next;return out;}
  void finish(){require(next==r.chunks,"unread web chunks");if(r.chunks)endfile(dat);}
 };
 // Dense blocks are verified against the full original source SHA and wins, not just sampled.
 std::vector<uint8_t> dense(int a,int b)const{Reader f(*this,a,b);require(f.r.kind=="dense","dense web block required");std::vector<uint8_t> raw(nbytes(f.r.pos));SHA256 sha;U wins=0;for(U c=0;c<f.r.chunks;++c){check_stop();U bits=std::min<U>(524288,f.r.pos-c*524288);auto buf=f.chunk(nbytes(bits));if(bits%8)require((buf.back()>>(bits%8))==0,"web padding");sha.update(buf.data(),buf.size());wins+=pop(buf.data(),buf.size());std::copy(buf.begin(),buf.end(),raw.begin()+c*65536);}f.finish();require(sha.finish()==f.r.source_sha&&wins==f.r.wins,"dense web SHA/wins mismatch");return raw;}
 // The generated IDs must match the published sparse stream exactly, in order.
 struct SparseWins{Reader reader;std::vector<uint8_t> buf;U pos=0,k=0,seen=0,wins=0;explicit SparseWins(const Web& w,int a,int b):reader(w,a,b){require(reader.r.kind=="sparse","sparse web block required");}
  void add(U id){if(pos==k){k=std::min<U>(4096,reader.r.count-seen);require(k>0,"more generated IDs than sparse web block");U first=reader.idx[2*reader.next];buf=reader.chunk(k*8+nbytes(k));U v;std::memcpy(&v,buf.data(),8);require(v==first,"sparse first mismatch");if(k%8)require((buf.back()>>(k%8))==0,"sparse padding");pos=0;}U v;std::memcpy(&v,buf.data()+8*pos,8);if(v!=id)throw std::runtime_error("generated ID differs from sparse web stream");wins+=(buf[8*k+pos/8]>>(pos%8))&1;++pos;++seen;}
  U finish(const std::string& sha){reader.finish();require(seen==reader.r.count&&wins==reader.r.wins&&(!seen||sha==reader.r.reach_sha),"sparse web count/SHA/wins mismatch");return wins;}
 };
};
}
