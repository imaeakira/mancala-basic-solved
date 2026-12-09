// Mancala Basic, resumable DFPN. GCC/Clang on Linux/WSL, C++17, zlib.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>
#include <unordered_map>
#include <functional>
#include <csignal>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <fcntl.h>
#include <sys/file.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#endif
#include <zlib.h>
#ifdef __BMI2__
#include <immintrin.h>
#endif
using namespace std; using U=uint64_t; using W=uint32_t;
constexpr W INF=1000000000, FIN=INF-1;
constexpr U MASK=(1ULL<<36)-1;
constexpr U lowmask(){U m=0;for(int i=0;i<6;i++)m|=31ULL<<(6*i);return m;}
constexpr U LO=lowmask(), HI=MASK^LO;
constexpr U VERSION=3;
struct PN {W p=0,d=0;};
static_assert(sizeof(PN)==8);
inline bool valid(PN x){return (x.p==0&&x.d==INF)||(x.p==INF&&x.d==0)||(x.p>0&&x.p<INF&&x.d>0&&x.d<INF);}
inline bool solved(PN x){return x.p==0||x.d==0;}
inline PN rev(PN x){return {x.d,x.p};}
inline W cap(U x){return W(min<U>(x,FIN));}
inline U mix(U x){x^=x>>30;x*=0xbf58476d1ce4e5b9ULL;x^=x>>27;x*=0x94d049bb133111ebULL;return x^(x>>31);}
inline int get(U x,int i){return (x>>(6*i))&63;}
inline U extract(U x,U m){
#ifdef __BMI2__
 return _pext_u64(x,m);
#else
 U o=0,b=1;while(m){U q=m&-m;if(x&q)o|=b;m^=q;b<<=1;}return o;
#endif
}
// Injective for <=48 total stones: at most one of 12 cells has its 32-bit set.
inline U key(U a,U b){U lo=extract(a,LO)|(extract(b,LO)<<30);U hi=extract(a,HI)|(extract(b,HI)<<6);return lo|((hi?__builtin_ctzll(hi)+1ULL:0)<<60);}
// Decode the exact packed key, including the single optional >=32 cell.
inline int key_stones(U k){int n=(k>>60)?32:0;for(int i=0;i<12;i++)n+=int((k>>(5*i))&31);return n;}
inline pair<U,U> key_rows(U k){U a=0,b=0;unsigned hi=k>>60;if(hi>12)throw runtime_error("invalid proof key");for(int i=0;i<12;i++){U x=((k>>(5*i))&31)+(hi==unsigned(i+1)?32:0);if(i<6)a|=x<<(6*i);else b|=x<<(6*(i-6));}return {a,b};}
struct Move {U a=0,b=0;bool same=false;};
Move delta[6][49];
void init(){for(int i=0;i<6;i++)for(int n=1;n<=48;n++){U a=0,b=0;for(int j=1;j<=n;j++){int p=(i+j)%14;if(p<6)a+=1ULL<<(6*p);else if(p>6&&p<13)b+=1ULL<<(6*(p-7));}delta[i][n]={a,b,(i+n)%7==6};}}
struct Pos {U a=0,b=0;};
inline Move sow(U a,U b,int i){int n=get(a,i);auto d=delta[i][n];return {(a^(U(n)<<(6*i)))+d.a,b+d.b,d.same};}
inline bool validpos(U a,U b){if((a|b)&~MASK)return false;int s=0;for(int i=0;i<6;i++)s+=get(a,i)+get(b,i);return s<=48;}
inline int stones(U a,U b){int s=0;for(int i=0;i<6;i++)s+=get(a,i)+get(b,i);return s;}
inline int rankpos(U a,U b){int s=0,w=0;for(int i=0;i<6;i++){int n=get(a,i)+get(b,i);s+=n;w+=n*(6-i);}return s*289+w;}
// Dense endgame database: colexicographic rank of 12 separators, with leftover stones implicit.
inline int fast_stones(U a,U b){return int((((a+b)*0x41041041ULL)>>30)&63);}
struct Endgame{
 int n;U choose[61][13]{};U count;vector<uint8_t> data;U filled=0;const uint8_t* mapped=nullptr;
#ifndef _WIN32
 int mapfd=-1;
#endif
 explicit Endgame(int lim,bool allocate=true):n(lim){if(n<1||n>27)throw runtime_error("tablebase size must be 1..27");for(int i=0;i<=n+12;i++){choose[i][0]=1;for(int j=1;j<=12&&j<=i;j++)choose[i][j]=choose[i-1][j-1]+choose[i-1][j];}count=choose[n+12][12];if(allocate)data.resize(bytes());}
 size_t bytes()const{return (count+3)/4;}
 const uint8_t* raw()const{return mapped?mapped:data.data();}
 Endgame(const Endgame&)=delete; Endgame& operator=(const Endgame&)=delete;
 ~Endgame(){
#ifndef _WIN32
 if(mapped)munmap((void*)mapped,bytes());if(mapfd>=0)close(mapfd);
#endif
 }
#ifndef _WIN32
 void map_readonly(const string&file){if(mapped||!data.empty())throw runtime_error("mapping requires an empty tablebase");mapfd=open(file.c_str(),O_RDONLY);if(mapfd<0)throw runtime_error("cannot open shared tablebase");if(flock(mapfd,LOCK_SH|LOCK_NB))throw runtime_error("shared tablebase locked");struct stat sb{};if(fstat(mapfd,&sb)||!S_ISREG(sb.st_mode)||U(sb.st_size)!=bytes())throw runtime_error("shared tablebase length mismatch");void*p=mmap(nullptr,bytes(),PROT_READ,MAP_PRIVATE,mapfd,0);if(p==MAP_FAILED)throw runtime_error("cannot map shared tablebase");mapped=(const uint8_t*)p;}
#endif
 inline U index(U a,U b)const{U ix=0;int pos=0;for(int i=0;i<6;i++){pos+=get(a,i);ix+=choose[pos+i][i+1];}for(int i=0;i<6;i++){pos+=get(b,i);ix+=choose[pos+i+6][i+7];}return ix;}
 inline uint8_t value(U ix)const{return (raw()[ix>>2]>>((ix&3)*2))&3;}
 inline void set(U ix,uint8_t v){data[ix>>2]|=v<<((ix&3)*2);++filled;}
 bool solve(U a,U b){U ix=index(a,b);auto v=value(ix);if(v)return v==2;bool win=!a;if(a&&b){for(int i=5;i>=0;i--)if(get(a,i)){auto m=sow(a,b,i);if(m.same?solve(m.a,m.b):!solve(m.b,m.a)){win=true;break;}}}set(ix,win?2:1);return win;}
 void enumerate(int i,int left,U a,U b){if(i==12){solve(a,b);return;}for(int x=0;x<=left;x++){if(i<6)enumerate(i+1,left-x,a|(U(x)<<(6*i)),b);else enumerate(i+1,left-x,a,b|(U(x)<<(6*(i-6))));}}
 void build(){enumerate(0,n,0,0);if(filled!=count)throw runtime_error("tablebase incomplete or rank collision");}
 // Colex rank is independent of the limit, and all distributions <= old.n form a prefix.
 void exact_layer(int i,int left,U a,U b){if(i==11){solve(a,b|(U(left)<<30));return;}for(int x=0;x<=left;x++){if(i<6)exact_layer(i+1,left-x,a|(U(x)<<(6*i)),b);else exact_layer(i+1,left-x,a,b|(U(x)<<(6*(i-6))));}}
 void extend(const Endgame&old){if(n<=old.n)throw runtime_error("extension must increase limit");copy(old.data.begin(),old.data.end(),data.begin());if(old.count%4)data[old.count/4]&=(1u<<(2*(old.count%4)))-1;filled=old.count;for(int k=old.n+1;k<=n;k++){exact_layer(0,k,0,0);if(filled!=choose[k+12][12])throw runtime_error("layer incomplete or rank collision");}if(filled!=count)throw runtime_error("extension incomplete");}
 bool lookup(U a,U b)const{auto v=value(index(a,b));if(v!=1&&v!=2)throw runtime_error("incomplete tablebase");return v==2;}
 void validate()const{for(U i=0;i<count;i++){auto v=value(i);if(v!=1&&v!=2)throw runtime_error("invalid tablebase entry");}}
};
struct Entry{U k=0;PN v{};};
struct Child{U a=0,b=0;PN v{};W same=0,i=0;};
struct Frame{U a=0,b=0;W phi=0,dl=0,phase=0,nc=0,bi=0;PN out{};W reserved=0;array<Child,6> ch{};};
static_assert(sizeof(Entry)==16&&sizeof(Child)==32&&sizeof(Frame)==240);
struct Head{U magic=0x4d42415349434446ULL,version=VERSION,bits=0,count=0,pathlen=0,roota=0,rootb=0,nodes=0,iters=0,hits=0,returns=0,solvedwrites=0,maxlevel=0,frames=0,done=0;PN result{};};
static_assert(sizeof(Head)==128);
struct Config{int bits=22,count=4;string path;};
Pos frompath(int count,const string &path,bool &flip){if(count<1||count>4)throw runtime_error("initial count must be 1..4");Pos p;for(int i=0;i<6;i++)p.a|=U(count)<<(6*i);p.b=p.a;flip=false;for(char c:path){if(c<'1'||c>'6'||!p.a||!p.b||!get(p.a,c-'1'))throw runtime_error("illegal or after-terminal path");auto m=sow(p.a,p.b,c-'1');p=m.same?Pos{m.a,m.b}:Pos{m.b,m.a};if(!m.same)flip=!flip;}return p;}
struct Gz{gzFile f=nullptr;explicit Gz(const string&p,const char*mode){f=gzopen(p.c_str(),mode);if(!f)throw runtime_error("open failed: "+p);gzbuffer(f,1<<20);}~Gz(){if(f)gzclose(f);}void write(const void*p,size_t n){auto q=(const unsigned char*)p;while(n){unsigned z=min<size_t>(n,1<<24);if(gzwrite(f,q,z)!=int(z))throw runtime_error("checkpoint write failure");q+=z;n-=z;}}void read(void*p,size_t n){auto q=(unsigned char*)p;while(n){unsigned z=min<size_t>(n,1<<24);int r=gzread(f,q,z);if(r<=0)throw runtime_error("checkpoint truncated or corrupt");q+=r;n-=r;}}void endread(){char c;int r=gzread(f,&c,1);int err=0;gzerror(f,&err);if(r!=0||(err!=Z_OK&&err!=Z_STREAM_END)||!gzeof(f))throw runtime_error("checkpoint invalid trailer");}void close(){auto x=f;f=nullptr;if(gzclose(x)!=Z_OK)throw runtime_error("checkpoint close failure");}};
struct Proof{uint8_t win=0, move=0;};
struct ProofRecord{U k; Proof v;};
// Exact-key open addressing. Values are 0=empty, 1=loss, 2..8=win (move 0..6).
// Separate arrays avoid struct padding and per-entry allocator/node overhead.
struct FlatProofs {
 vector<U> keys; vector<uint8_t> vals; size_t used=0;
 size_t size()const{return used;}
 size_t capacity()const{return keys.size();}
 static uint8_t code(Proof p){return p.win?uint8_t(2+p.move):1;}
 static size_t slot(U hash,size_t capacity){return size_t((static_cast<__uint128_t>(hash)*capacity)>>64);}
 static size_t nextslot(size_t i,size_t capacity){return i+1==capacity?0:i+1;}
 size_t locate(U k,U hash)const{size_t c=keys.size(),i=slot(hash,c);while(vals[i]&&keys[i]!=k)i=nextslot(i,c);return i;}
 void reserve(size_t n){
  size_t c=max<size_t>(16,capacity());while(n>c-c/6){
   if(c>numeric_limits<size_t>::max()/2)throw runtime_error("proof capacity overflow");
   if(c<1048576)c*=2;else {
    size_t need=n+n/5+16;
    c=max(c+c/8,need);
    c=(c+1048575)&~size_t(1048575);
   }
  }
  if(c<=capacity())return;
  vector<U> nk(c);vector<uint8_t> nv(c);
  for(size_t i=0;i<capacity();i++)if(vals[i]){
   size_t j=slot(mix(keys[i]),c);while(nv[j])j=nextslot(j,c);
   nk[j]=keys[i];nv[j]=vals[i];
  }
  keys.swap(nk);vals.swap(nv);
 }
 uint8_t get(U k,U hash)const{return keys.empty()?0:vals[locate(k,hash)];}
 bool insert(U k,Proof p,U hash){if(keys.empty())reserve(1);auto i=locate(k,hash);uint8_t v=vals[i],w=code(p);if(v){if((v==1)!=(w==1))throw runtime_error("contradictory exact proof");if(v!=2||w==2)return false;vals[i]=w;return true;}if(used+1>capacity()-capacity()/6){reserve(used+1);i=locate(k,hash);}keys[i]=k;vals[i]=w;++used;return true;}
};
constexpr size_t BLOCK_ENTRIES=65536;
struct Engine{
 Config cfg;Head h;vector<Entry> tt;vector<U> local;vector<Frame> st;size_t mask=0;bool flip=false;
 const Endgame* endgame=nullptr; bool durable=false; vector<uint8_t> dirty; FlatProofs proofs; vector<ProofRecord> pending; vector<U> bloom;
 void enable_durable(){durable=true;dirty.assign((tt.size()+BLOCK_ENTRIES-1)/BLOCK_ENTRIES,1);bloom.assign(1<<20,0);}
 void addproof(U k,Proof p,bool enqueue){if(p.win>1||p.move>6||(!p.win&&p.move))throw runtime_error("bad exact proof");// A dense table already contains every covered exact state, so don't duplicate it in the RAM map.
  // Existing SQLite rows remain intact. Validate covered records rather than silently ignoring a contradiction.
  if(endgame&&key_stones(k)<=endgame->n){auto [a,b]=key_rows(k);if(endgame->lookup(a,b)!=bool(p.win))throw runtime_error("proof contradicts tablebase");return;}
  U h=mix(k);bool newkey=!p.move||!enqueue||!proofs.get(k,h);if(!proofs.insert(k,p,h))return;size_t ix=h&((1ULL<<26)-1);bloom[ix>>6]|=1ULL<<(ix&63);if(enqueue&&newkey)pending.push_back({k,p});}
 inline bool proven(U k,PN &v){if(!durable)return false;U h=mix(k);size_t ix=h&((1ULL<<26)-1);if(!(bloom[ix>>6]&(1ULL<<(ix&63))))return false;auto p=proofs.get(k,h);if(!p)return false;v=p==1?PN{INF,0}:PN{0,INF};return true;}
 explicit Engine(Config c,Pos root):cfg(move(c)){if(cfg.bits<8||cfg.bits>26)throw runtime_error("bits must be 8..26");if(!validpos(root.a,root.b)||(!root.a&&!root.b))throw runtime_error("invalid root");h.bits=cfg.bits;h.count=cfg.count;h.pathlen=cfg.path.size();h.roota=root.a;h.rootb=root.b;tt.resize(1ULL<<cfg.bits);mask=tt.size()-1;local.resize(1<<18);st.reserve(512);push(root.a,root.b,INF,INF);}
 inline bool clearable(U a){if(!a)return true;size_t ix=mix(a)&(local.size()-1);U old=local[ix];if((old>>1)==a)return old&1;bool yes=false;for(int i=5;i>=0;i--){if(!get(a,i))continue;auto m=sow(a,0,i);if(!m.a||(m.same&&clearable(m.a))){yes=true;break;}}local[ix]=(a<<1)|yes;return yes;}
 inline int evalrow(U a){int sum=0,occ=0,dist=0,bonus=0;for(int i=0;i<6;i++){int n=get(a,i);sum+=n;occ+=n!=0;dist+=min(n,6-i);if(n&&delta[i][n].same)bonus++;}return -sum*16-occ*12-dist*2+bonus*8;}
 inline PN heuristic(U a,U b){if(!a)return {0,INF};if(!b)return {INF,0};if(endgame&&fast_stones(a,b)<=endgame->n)return endgame->lookup(a,b)?PN{0,INF}:PN{INF,0};if(clearable(a))return {0,INF};int e=evalrow(a)-evalrow(b);return e>=0?PN{1,W(1+min(12,e/50))}:PN{W(1+min(12,-e/50)),1};}
 inline bool cached(U a,U b,PN &v){U k=key(a,b);auto &e=tt[mix(k)&mask];if(e.k==k&&(e.v.p||e.v.d)){if(solved(e.v)){v=e.v;return true;}if(proven(k,v))return true;if(endgame&&fast_stones(a,b)<=endgame->n){v=endgame->lookup(a,b)?PN{0,INF}:PN{INF,0};return true;}v=e.v;return true;}return proven(k,v);}
 inline PN lookup(U a,U b){PN v;if(cached(a,b,v)){++h.hits;return v;}return heuristic(a,b);}
 inline void put(U a,U b,PN v,W witness=0){if(!valid(v))throw runtime_error("invalid PN");U k=key(a,b);size_t ix=mix(k)&mask;auto &e=tt[ix];if(durable&&solved(v))addproof(k,{uint8_t(v.p==0),uint8_t(witness)},true);if(e.k==k&&(e.v.p||e.v.d)&&solved(e.v)){if(solved(v)&&(e.v.p!=v.p||e.v.d!=v.d))throw runtime_error("contradictory proof");return;}if(e.k==k&&e.v.p==v.p&&e.v.d==v.d)return;e={k,v};if(durable)dirty[ix/BLOCK_ENTRIES]=1;if(solved(v))++h.solvedwrites;}

 void push(U a,U b,W phi,W dl){Frame f{};f.a=a;f.b=b;f.phi=phi;f.dl=dl;st.push_back(f);}
 void finish(PN v,bool save){auto &f=st.back();if(save){W witness=0;if(!v.p)for(W j=0;j<f.nc;j++)if(!f.ch[j].v.p){witness=f.ch[j].i+1;break;}put(f.a,f.b,v,witness);}st.pop_back();++h.returns;if(st.empty()){if(durable&&solved(v))addproof(key(h.roota,h.rootb),{uint8_t(v.p==0),0},true);h.done=solved(v);h.result=v;if(!h.done)throw runtime_error("root reached threshold without proof");return;}auto &p=st.back();auto &c=p.ch[p.bi];c.v=c.same?v:rev(v);for(W j=0;j<p.nc;j++)if(j!=p.bi&&!solved(p.ch[j].v)){auto &r=p.ch[j];PN x;if(cached(r.a,r.b,x))r.v=r.same?x:rev(x);}}
 // Exactly one state-machine transition; no native recursion except the local clear test.
 void step(){auto &f=st.back();if(f.phase==0){++h.nodes;h.maxlevel=max(h.maxlevel,U(st.size()-1));PN known=lookup(f.a,f.b);if(solved(known)||known.p>=f.phi||known.d>=f.dl){finish(known,false);return;}
  for(int i=5;i>=0;i--)if(get(f.a,i)){auto x=sow(f.a,f.b,i);auto &c=f.ch[f.nc++];c={x.same?x.a:x.b,x.same?x.b:x.a,{},W(x.same),W(i)};c.v=lookup(c.a,c.b);if(!c.same)c.v=rev(c.v);}
  // Previous depth-limited research preferred 3 then 6; bias only fresh initial estimates, never a proof.
  if(cfg.count==4&&cfg.path.empty()&&st.size()==1){for(W j=0;j<f.nc;j++){auto &c=f.ch[j];if(c.i==2&&!solved(c.v)&&c.v.p==1&&c.v.d==1)c.v.d=2;}}
  f.phase=1;return;}
  ++h.iters;W p=INF,p2=INF;U d=0;int bi=-1;bool win=false;for(W j=0;j<f.nc;j++){auto v=f.ch[j].v;if(!v.p)win=true;d+=v.d;if(v.p<p||(v.p==p&&bi>=0&&v.d>f.ch[bi].v.d)){p2=p;p=v.p;bi=j;}else p2=min(p2,v.p);}
  PN out=win?PN{0,INF}:!d?PN{INF,0}:PN{p,cap(d)};f.out=out;
  if(solved(out)||out.p>=f.phi||out.d>=f.dl){finish(out,true);return;}
  if(bi<0)throw runtime_error("no child on unresolved node");f.bi=W(bi);auto c=f.ch[bi];W cp=min(f.phi,p2==INF?INF:W(min<U>(INF,U(p2)+max<W>(1,p2/4))));W cd=W(min<U>(INF,U(f.dl)-out.d+c.v.d));if(cp<=c.v.p||cd<=c.v.d)throw runtime_error("non-increasing child thresholds");
  push(c.a,c.b,c.same?cp:cd,c.same?cd:cp);
 }
 void status(ostream&o){o<<"nodes="<<h.nodes<<" iterations="<<h.iters<<" hits="<<h.hits<<" returns="<<h.returns<<" solved_writes="<<h.solvedwrites<<" maxlevel="<<h.maxlevel<<" stack="<<st.size()<<" done="<<h.done; if(h.done)o<<" result="<<(h.result.p==0?"WIN":"LOSS");else if(!st.empty())o<<" root_p="<<st.front().out.p<<" root_d="<<st.front().out.d;o<<"\n";
  if(!st.empty()&&st.front().phase==1){for(W j=0;j<st.front().nc;j++){auto c=st.front().ch[j];o<<" move="<<c.i+1<<" p="<<c.v.p<<" d="<<c.v.d<<" status="<<(c.v.p==0?"WIN":c.v.d==0?"LOSS":"UNKNOWN")<<"\n";}}else if(h.done){for(int i=0;i<6;i++)if(get(h.roota,i)){auto m=sow(h.roota,h.rootb,i);PN v;if(cached(m.same?m.a:m.b,m.same?m.b:m.a,v)){if(!m.same)v=rev(v);o<<" move="<<i+1<<" cached_p="<<v.p<<" cached_d="<<v.d<<"\n";}}}}

#ifndef MANCALA_TEST
 void save(const string&file){if(file.empty())throw runtime_error("empty checkpoint path");h.frames=st.size();h.pathlen=cfg.path.size();string tmp=file+".tmp";{Gz g(tmp,"wb1");g.write(&h,sizeof h);g.write(cfg.path.data(),cfg.path.size());g.write(tt.data(),tt.size()*sizeof(Entry));if(!st.empty())g.write(st.data(),st.size()*sizeof(Frame));g.close();}int fd=open(tmp.c_str(),O_RDONLY);if(fd<0)throw runtime_error("checkpoint sync open failure");int rc=fsync(fd);close(fd);if(rc)throw runtime_error("checkpoint sync failure");filesystem::rename(tmp,file);auto dir=filesystem::path(file).parent_path();if(dir.empty())dir=".";fd=open(dir.c_str(),O_RDONLY|O_DIRECTORY);if(fd>=0){fsync(fd);close(fd);}}

#endif
 void load(const string&file){Gz g(file,"rb");Head in{};g.read(&in,sizeof in);if(in.magic!=h.magic||in.version!=h.version||in.bits!=h.bits||in.count!=h.count||in.pathlen!=cfg.path.size()||in.roota!=h.roota||in.rootb!=h.rootb||in.frames>10000||in.done>1||((in.frames==0)!=bool(in.done))||(in.done&&(!valid(in.result)||!solved(in.result))))throw runtime_error("checkpoint header mismatch");string path(in.pathlen,'\0');g.read(path.data(),path.size());if(path!=cfg.path)throw runtime_error("checkpoint path mismatch");g.read(tt.data(),tt.size()*sizeof(Entry));st.resize(in.frames);if(!st.empty())g.read(st.data(),st.size()*sizeof(Frame));g.endread();g.close();validate(in);h=in;}
 void validate(const Head& in){if(in.magic!=h.magic||in.version!=h.version||in.bits!=h.bits||in.count!=h.count||in.pathlen!=cfg.path.size()||in.roota!=h.roota||in.rootb!=h.rootb||in.frames!=st.size()||in.frames>10000||in.done>1||((in.frames==0)!=bool(in.done))||(in.done&&(!valid(in.result)||!solved(in.result))))throw runtime_error("checkpoint header mismatch");for(size_t i=0;i<tt.size();i++){auto e=tt[i];if(e.v.p||e.v.d){if(!valid(e.v)||(mix(e.k)&mask)!=i)throw runtime_error("checkpoint table invalid");}else if(e.k)throw runtime_error("checkpoint empty key invalid");}
  if(!st.empty()&&(st[0].a!=h.roota||st[0].b!=h.rootb||st[0].phi!=INF||st[0].dl!=INF))throw runtime_error("checkpoint root mismatch");for(size_t k=0;k<st.size();k++){auto &f=st[k];if(!validpos(f.a,f.b)||!f.phi||f.phi>INF||!f.dl||f.dl>INF||f.phase>1||f.nc>6||(f.phase==0&&(f.nc||k+1!=st.size()))||(f.phase==1&&(!f.nc||f.bi>=f.nc)))throw runtime_error("checkpoint frame invalid");if(f.phase==1){W seen=0;for(W j=0;j<f.nc;j++){auto c=f.ch[j];if(c.i>=6||!get(f.a,c.i)||((seen>>c.i)&1)||c.same>1||!valid(c.v))throw runtime_error("checkpoint child invalid");seen|=1U<<c.i;auto m=sow(f.a,f.b,c.i);if(c.same!=W(m.same)||c.a!=(m.same?m.a:m.b)||c.b!=(m.same?m.b:m.a))throw runtime_error("checkpoint child move mismatch");}for(int i=0;i<6;i++)if(bool(get(f.a,i))!=bool((seen>>i)&1))throw runtime_error("checkpoint missing child");}if(k+1<st.size()){auto c=f.ch[f.bi];auto &n=st[k+1];if(n.a!=c.a||n.b!=c.b||rankpos(n.a,n.b)>=rankpos(f.a,f.b))throw runtime_error("checkpoint stack mismatch");}}
  }
};
#ifdef _WIN32
struct FileLock{HANDLE h=INVALID_HANDLE_VALUE;explicit FileLock(const string&file){h=CreateFileW(filesystem::u8path(file+".lock").wstring().c_str(),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);if(h==INVALID_HANDLE_VALUE)throw runtime_error("checkpoint already in use or lock open failed");}~FileLock(){if(h!=INVALID_HANDLE_VALUE)CloseHandle(h);}FileLock(const FileLock&)=delete;};
#else
struct FileLock {int fd=-1;explicit FileLock(const string& file){fd=open((file+".lock").c_str(),O_CREAT|O_RDWR,0600);if(fd<0)throw runtime_error("cannot open checkpoint lock");if(flock(fd,LOCK_EX|LOCK_NB)){close(fd);fd=-1;throw runtime_error("checkpoint already in use");}}~FileLock(){if(fd>=0)close(fd);}FileLock(const FileLock&)=delete;};
#endif
volatile sig_atomic_t interrupted=0;void sig(int){interrupted=1;}
#ifndef MANCALA_TEST
int main(int argc,char**argv){try{if(argc<6||argc>8)throw runtime_error("usage: resume new|load FILE SECONDS BITS COUNT [PATH|-] [MAX_NEW_NODES] (SECONDS=0 disables time limit)");string mode=argv[1],file=argv[2];if(mode!="new"&&mode!="load")throw runtime_error("new or load required");double seconds=stod(argv[3]);if(!(seconds>=0))throw runtime_error("invalid seconds");Config c{stoi(argv[4]),stoi(argv[5]),argc>6&&string(argv[6])!="-"?argv[6]:""};U maxnodes=argc>7?stoull(argv[7]):0;if(!seconds&&!maxnodes)throw runtime_error("need time or node limit");FileLock lock(file);if(mode=="new"&&filesystem::exists(file))throw runtime_error("refusing to overwrite existing checkpoint");init();bool flip=false;auto root=frompath(c.count,c.path,flip);Engine e(c,root);if(mode=="load")e.load(file);signal(SIGINT,sig);signal(SIGTERM,sig);cout<<"START mode="<<mode<<" path="<<(c.path.empty()?"root":c.path)<<" turn="<<(flip?"B":"A")<<" a=";for(int i=0;i<6;i++)cout<<get(root.a,i)<<",";cout<<" b=";for(int i=0;i<6;i++)cout<<get(root.b,i)<<",";cout<<" stones="<<stones(root.a,root.b)<<" prior_nodes="<<e.h.nodes<<"\n";cout.flush();auto start=chrono::steady_clock::now();auto elapsed=[&](){return chrono::duration<double>(chrono::steady_clock::now()-start).count();};U initial=e.h.nodes,steps=0;double interval=60; if(const char* env=getenv("MANCALA_CHECKPOINT_SECONDS")){interval=stod(env);if(!(interval>0))throw runtime_error("invalid checkpoint interval");} double next=interval;while(!e.h.done){if(interrupted||(maxnodes&&e.h.nodes-initial>=maxnodes))break;if((steps++&0x3fff)==0){double t=elapsed();if(seconds&&t>=seconds)break;if(t>=next){e.save(file);cout<<"PERIODIC seconds="<<t<<" ";e.status(cout);cout.flush();next=elapsed()+interval;}}e.step();}double sec=elapsed();e.save(file);cout<<"END seconds="<<sec<<" new_nodes="<<e.h.nodes-initial<<" ";e.status(cout);cout<<"CHECKPOINT "<<file<<" bytes="<<filesystem::file_size(file)<<"\n";return 0;}catch(const exception&e){cerr<<"ERROR: "<<e.what()<<"\n";return 2;}}
#endif
