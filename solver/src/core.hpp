#pragma once
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstdint>
#include <cstring>
#include <exception>
#include <functional>
#include <iomanip>
#include <iostream>
#include <map>
#include <mutex>
#include <numeric>
#include <sstream>
#include <stdexcept>
#include <thread>
#include <tuple>
#include <vector>
namespace mc {
using U=uint64_t; using W=uint32_t; using Row=std::array<uint8_t,6>;
using Clock=std::chrono::steady_clock;
inline double seconds(Clock::time_point p){return std::chrono::duration<double>(Clock::now()-p).count();}
inline void require(bool p,const std::string& s){if(!p)throw std::runtime_error(s);}
inline U C[61][13]{};
inline void init(){for(int n=0;n<=60;++n){C[n][0]=1;for(int k=1;k<=12&&k<=n;++k) C[n][k]=(n?C[n-1][k-1]+C[n-1][k]:0);}}
inline W nr(int m){return W(C[m+5][5]);}
inline U positions(int A,int B){return U(nr(A))*nr(B);}
inline U nbytes(U n){return (n+7)/8;}
inline int sum(const Row& a){return std::accumulate(a.begin(),a.end(),0);}
inline int weight(const Row& a){int s=0;for(int i=0;i<6;++i)s+=i*a[i];return s;}
inline W rank(const Row& a,int m){U r=0;for(int j=0;j<5;++j){int p=5-j;r+=C[m+p][p]-C[m-a[j]+p][p];m-=a[j];}return W(r);}
inline Row unrank(int m,W r){require(r<nr(m),"rank out of range");Row a{};for(int j=0;j<5;++j){int p=4-j;while(r>=C[m+p][p]){r-=W(C[m+p][p]);--m;++a[j];}}a[5]=uint8_t(m);return a;}
struct Move{Row a{},b{};bool same=false;};
struct Delta{Row a{},b{};int goals=0,add=0;bool same=false;};
inline Delta deltas[6][49];
inline void init_moves(){for(int i=0;i<6;++i)for(int k=1;k<=48;++k){Delta d;for(int j=1;j<=k;++j){int p=(i+j)%14;if(p<6)++d.a[p];else if(p==6||p==13)++d.goals;else{++d.b[p-7];++d.add;}}d.same=(i+k)%7==6;deltas[i][k]=d;}}
inline Row plus(Row a,const Row& b){for(int i=0;i<6;++i)a[i]+=b[i];return a;}
inline Move sow(Row a,Row b,int i){int k=a[i];require(k>0,"empty hole");const auto& d=deltas[i][k];a[i]=0;return {plus(a,d.a),plus(b,d.b),d.same};}
struct Rows{int m;std::vector<Row> a;std::vector<std::vector<W>> weights;std::vector<std::array<W,6>> intra;
 explicit Rows(int m_):m(m_),weights(5*m+1){a.reserve(nr(m));Row x{};gen(x,0,m);}
 void gen(Row& x,int j,int left){if(j==5){x[j]=uint8_t(left);a.push_back(x);return;}for(int k=0;k<=left;++k){x[j]=uint8_t(k);gen(x,j+1,left-k);}}
 void prepare(){intra.resize(a.size());for(W r=0;r<a.size();++r){weights[weight(a[r])].push_back(r);auto& arr=intra[r];arr.fill(UINT32_MAX);for(int i=0;i<6;++i){int k=a[r][i];if(k&&i+k<=5){Row x=a[r];x[i]=0;x=plus(x,deltas[i][k].a);arr[i]=rank(x,m);}}}}
};
inline std::atomic<bool> interrupted{false};static_assert(std::atomic<bool>::is_always_lock_free);
struct Stop:std::exception{const char* what()const noexcept override{return "interrupted";}};
inline void check_stop(){if(interrupted.load(std::memory_order_relaxed))throw Stop{};}
class Pool{
 std::vector<std::thread> workers;std::mutex mu;std::condition_variable start,done;bool quit=false;size_t version=0,remaining=0,count=0,grain=1;std::atomic<size_t> next{0};std::function<void(size_t,size_t)> job;std::exception_ptr error;
 void loop(){size_t seen=0;for(;;){std::unique_lock<std::mutex> l(mu);start.wait(l,[&]{return quit||version!=seen;});if(quit)return;seen=version;l.unlock();try{for(;;){if(interrupted.load(std::memory_order_relaxed))break;size_t i=next.fetch_add(grain);if(i>=count)break;job(i,std::min(i+grain,count));}}catch(...){std::lock_guard<std::mutex> g(mu);if(!error)error=std::current_exception();next.store(count);}l.lock();if(--remaining==0)done.notify_one();}}
 public:explicit Pool(int n){try{for(int i=0;i<n;++i)workers.emplace_back([this]{loop();});}catch(...){shutdown();throw;}}~Pool(){shutdown();}void shutdown(){{std::lock_guard<std::mutex> g(mu);quit=true;}start.notify_all();for(auto& t:workers)if(t.joinable())t.join();}
 template<class F>void run(size_t n,size_t g,F f){check_stop();if(!n)return;if(workers.size()<=1||n<=g){for(size_t i=0;i<n;i+=g){check_stop();f(i,std::min(i+g,n));}return;}std::unique_lock<std::mutex> l(mu);count=n;grain=g;next=0;job=f;error=nullptr;remaining=workers.size();++version;start.notify_all();done.wait(l,[&]{return remaining==0;});job={};if(error)std::rethrow_exception(error);check_stop();}
};
// Each row begins on a separate 64-bit word, so parallel row writers never share a word.
struct Matrix{W rows=0,cols=0;size_t stride=0;std::vector<U> data;
 Matrix()=default;Matrix(W r,W c):rows(r),cols(c),stride((U(c)+63)/64),data(U(r)*stride){}
 U* row(W r){return data.data()+U(r)*stride;}const U* row(W r)const{return data.data()+U(r)*stride;}
 static bool get(const U* p,W c){return (p[c>>6]>>(c&63))&1;}
 static void set(U* p,W c){p[c>>6]|=U(1)<<(c&63);}
 bool get(W r,W c)const{return get(row(r),c);}
 U tailmask()const{return cols%64?(U(1)<<(cols%64))-1:~U(0);}
 void mask(U* p)const{p[stride-1]&=tailmask();}
 void all(U* p)const{std::fill(p,p+stride,~U(0));mask(p);}
};
struct Raw{U bits=0;std::vector<U> words;explicit Raw(U n):bits(n),words((n+63)/64){};U bytes()const{return nbytes(bits);}uint8_t* ptr(){return reinterpret_cast<uint8_t*>(words.data());}const uint8_t* ptr()const{return reinterpret_cast<const uint8_t*>(words.data());}bool get(U i)const{return (words[i>>6]>>(i&63))&1;}void set(U i){words[i>>6]|=U(1)<<(i&63);}};
inline void endian_check(){const U v=1;require(*reinterpret_cast<const uint8_t*>(&v)==1,"little-endian host required");}
inline Raw pack(const Matrix& m){Raw r(U(m.rows)*m.cols);for(W a=0;a<m.rows;++a){if((a&4095)==0)check_stop();U pos=U(a)*m.cols;size_t j=pos>>6;unsigned off=pos&63;const U* p=m.row(a);for(size_t k=0;k<m.stride;++k){U v=p[k];r.words[j+k]|=v<<off;if(off&&j+k+1<r.words.size())r.words[j+k+1]|=v>>(64-off);}}return r;}
inline Matrix unpack(const Raw& r,W rows,W cols,Pool& pool){require(r.bits==U(rows)*cols,"unpack size");Matrix m(rows,cols);pool.run(rows,32,[&](size_t lo,size_t hi){for(W a=lo;a<hi;++a){U pos=U(a)*cols;size_t j=pos>>6;unsigned off=pos&63;U* p=m.row(a);for(size_t k=0;k<m.stride;++k){U v=r.words[j+k]>>off;if(off&&j+k+1<r.words.size())v|=r.words[j+k+1]<<(64-off);p[k]=v;}m.mask(p);}});return m;}
inline Matrix transpose(const Matrix& m,Pool& pool){Matrix z(m.cols,m.rows);pool.run(m.stride,1,[&](size_t lo,size_t hi){for(size_t cb=lo;cb<hi;++cb)for(size_t rb=0;rb<(U(m.rows)+63)/64;++rb){U v[64]{};for(size_t r=0;r<64&&rb*64+r<m.rows;++r)v[r]=m.row(W(rb*64+r))[cb];U mask=0x00000000ffffffffULL;for(int s=32;s;s>>=1){for(int k=0;k<64;++k)if(!(k&s)){U t=((v[k]>>s)^v[k+s])&mask;v[k]^=t<<s;v[k+s]^=t;}if(s>1)mask^=mask<<(s>>1);}for(size_t c=0;c<64&&cb*64+c<m.cols;++c)z.row(W(cb*64+c))[rb]=v[c];}});return z;}
inline void or_child(U* dst,const U* src,const Matrix& m,bool same){if(same)for(size_t j=0;j<m.stride;++j)dst[j]|=src[j];else for(size_t j=0;j<m.stride;++j)dst[j]|=~src[j];m.mask(dst);}
} // namespace mc
