// Reference comparison: read original solver reach lists, independently recompute fingerprints,
// compare every ID with the new persisted set, and verify counts/terminal/wins (test pattern).
#include "../../solver/src/core.hpp"
#include "../../solver/src/sha256.hpp"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
namespace fs=std::filesystem;
using U=uint64_t;using K=std::pair<int,int>;
void need(bool b,const std::string& s){if(!b)throw std::runtime_error(s);}
std::string two(int n){return (n<10?"0":"")+std::to_string(n);}
std::string stem(int a,int b){return "A"+two(a)+"_B"+two(b);}
U mix(U v){v+=UINT64_C(0x9e3779b97f4a7c15);v=(v^(v>>30))*UINT64_C(0xbf58476d1ce4e5b9);v=(v^(v>>27))*UINT64_C(0x94d049bb133111eb);return v^(v>>31);}
U pattern(U i,int a,int b){if(!a)return 1;if(!b)return 0;constexpr uint8_t p[]={0xa5,0x5a,0x3c,0xc3};return (p[(i/8)%4]>>(i%8))&1;}
struct Old{U count;std::string sha;};
int main(int argc,char**argv){try{need(argc==3||argc==4,"compare_ref NEW REFERENCE [pattern]");bool pat=argc==4;need(!pat||std::string(argv[3])=="pattern","unknown comparison option");mc::init();fs::path cur=argv[1],ref=argv[2];std::map<K,Old> old;std::map<int,std::pair<U,U>> layers;std::string line,extra;
 {std::ifstream f(ref/"manifest.tsv");need(bool(std::getline(f,line))&&line=="n\tA\tB\tcount\tsha256","reference manifest header");while(std::getline(f,line)){std::istringstream s(line);int n,a,b;Old o;need(bool(s>>n>>a>>b>>o.count>>o.sha)&&!(s>>extra)&&n==a+b&&old.emplace(K{a,b},o).second,"bad old record");}need(f.eof()&&!f.bad(),"old manifest read error");}
 {std::ifstream f(ref/"layer_counts.tsv");need(bool(std::getline(f,line))&&line=="n\tcount\tterminal","reference layer header");while(std::getline(f,line)){std::istringstream s(line);int n;U c,t;need(bool(s>>n>>c>>t)&&!(s>>extra)&&layers.emplace(n,std::make_pair(c,t)).second,"bad old layer");}need(f.eof()&&!f.bad(),"old layers read error");}
 std::map<int,std::pair<U,U>> observed;std::set<K> keys;U total=0,partitions=0;std::ifstream f(cur/"blocks.tsv");need(bool(std::getline(f,line))&&line=="n\tA\tB\tcount\tterminal\thsum\thxor\tmover_wins\treach_sha256\tstorage\tdata_bytes\tdata_sha256","new header");std::vector<U> buf(1<<17),newbuf(1<<17);
 while(std::getline(f,line)){std::istringstream s(line);int n,a,b;U count,terminal,bytes;std::string hs,hx,wins,sha,storage,datasha;need(bool(s>>n>>a>>b>>count>>terminal>>hs>>hx>>wins>>sha>>storage>>bytes>>datasha)&&!(s>>extra),"bad new row");need(n==a+b&&layers.count(n)&&keys.insert({a,b}).second,"new coverage/duplicate");++partitions;auto o=old.find({a,b});U want=o==old.end()?0:o->second.count;need(count==want&&terminal==((a&&b)?0:count),"count or terminal mismatch "+stem(a,b));if(count&&sha!="-")need(sha==o->second.sha,"u64 SHA mismatch "+stem(a,b));U hsum=0,hxor=0,w=0,prev=0;auto rel=fs::path("n"+two(n))/(stem(a,b));
 if(count){auto op=ref/rel;op+=".u64";auto cp=ref/rel;cp+=".refbits";bool compact=fs::is_regular_file(cp);need(compact!=fs::is_regular_file(op),"missing or ambiguous reference payload");if(compact)op=cp;std::ifstream ids(op,std::ios::binary);need(bool(ids),"open old reference");auto np=cur/rel;np+=(storage=="bitmap"?".bitmap":".u64");need(fs::file_size(np)==bytes,"new payload size");std::ifstream nf(np,std::ios::binary);need(bool(nf),"open new payload");std::vector<U> bits;U na=mc::nr(a),nb=mc::nr(b),stride=(nb+63)/64;
  if(storage=="bitmap"){need(bytes==na*stride*8,"bitmap length");bits.resize(bytes/8);nf.read(reinterpret_cast<char*>(bits.data()),bytes);need(U(nf.gcount())==bytes,"bitmap short");U pop=0;for(U v:bits)pop+=__builtin_popcountll(v);need(pop==count,"bitmap popcount differs");if(nb%64)for(U r=0;r<na;++r)need((bits[r*stride+stride-1]>>(nb%64))==0,"bitmap row padding");}else need(storage=="u64"&&bytes==count*8,"unknown storage");
  U seen=0;mc::SHA256 logical_sha;auto consume=[&](const U* p,size_t len){logical_sha.update(p,len*8);if(storage=="u64"){nf.read(reinterpret_cast<char*>(newbuf.data()),len*8);need(size_t(nf.gcount())==len*8&&std::equal(p,p+len,newbuf.begin()),"sparse ID mismatch");}for(size_t j=0;j<len;++j){U id=p[j];if(id>=na*nb||((seen||j)&&id<=prev))throw std::runtime_error("reference IDs invalid");prev=id;if(storage=="bitmap"){U r=id/nb,c=id%nb;if(!((bits[r*stride+(c>>6)]>>(c&63))&1))throw std::runtime_error("missing bitmap ID "+stem(a,b));}U v=mix((U(a*64+b)<<40)|id);hsum+=v;hxor^=v;if(pat)w+=pattern(id,a,b);}seen+=len;};
  if(!compact){need(fs::file_size(op)==count*8,"old u64 size");for(U off=0;off<count;off+=buf.size()){size_t len=std::min<U>(buf.size(),count-off);ids.read(reinterpret_cast<char*>(buf.data()),len*8);need(size_t(ids.gcount())==len*8,"short ref");consume(buf.data(),len);}}
  else{U words=(na*nb+63)/64;need(fs::file_size(op)==words*8,"compact ref bitmap length");std::vector<U> packed(1<<17),out;out.reserve(1<<17);for(U off=0;off<words;off+=packed.size()){size_t len=std::min<U>(packed.size(),words-off);ids.read(reinterpret_cast<char*>(packed.data()),len*8);need(size_t(ids.gcount())==len*8,"compact ref short");for(size_t j=0;j<len;++j){U v=packed[j];while(v){U id=(off+j)*64+__builtin_ctzll(v);v&=v-1;out.push_back(id);if(out.size()==(1<<17)){consume(out.data(),out.size());out.clear();}}}}if(!out.empty())consume(out.data(),out.size());}
  need(seen==count&&logical_sha.finish()==o->second.sha&&ids.peek()==EOF&&!ids.bad()&&nf.peek()==EOF&&!nf.bad(),"reference logical SHA/count or trailing payload mismatch");old.erase(o);
 }
 need(hsum==std::stoull(hs,nullptr,16)&&hxor==std::stoull(hx,nullptr,16),"fingerprint mismatch "+stem(a,b));if(pat)need(wins==std::to_string(w),"synthetic win count mismatch "+stem(a,b));auto& l=observed[n];l.first+=count;l.second+=terminal;total+=count;
 }
 need(f.eof()&&!f.bad()&&old.empty()&&observed==layers,"layer totals or old partition coverage mismatch");U expected=0;for(auto& [n,v]:layers)expected+=n+1;need(partitions==expected,"partition coverage mismatch");std::cout<<"MATCH layers="<<layers.size()<<" partitions="<<partitions<<" ids="<<total<<(pat?" synthetic wins also matched":"")<<'\n';return 0;}catch(const std::exception&e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}
