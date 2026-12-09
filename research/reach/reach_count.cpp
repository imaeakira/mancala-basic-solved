// 初期局面から到達できる局面の数を、盤上の石の数（層）ごとに数える計測の道具（解析器とは別の、照合用の数え上げ）。
// 局面は手番の人から見た (a, b)。層の大きい順に処理し、同じ層の中は自陣の中だけの着手で閉じるまで広げる。
// 使い方: reach_count [上限の件数（1層の集合の大きさの上限・既定 1.3e9）] [止める層（既定 0）]
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <chrono>
using U = uint64_t;
static U Ncomp[7][64];  // Ncomp[p][r] = r 個を p 個の穴に分ける数
static U N6(int m){ return Ncomp[6][m]; }
static U rank6(const uint8_t* x, int m){ U r=0; int s=0; for(int j=0;j<5;j++){ for(int v=0;v<x[j];v++) r+=Ncomp[5-j][m-s-v]; s+=x[j]; } return r; }
struct Set {  // 開番地法のハッシュ集合（キーは 0 以外）
  std::vector<U> t; U n=0, mask=0;
  void init(U cap){ U c=1; while(c<cap*2) c<<=1; t.assign(c,0); mask=c-1; n=0; }
  static U h(U k){ k^=k>>33; k*=0xff51afd7ed558ccdULL; k^=k>>33; k*=0xc4ceb9fe1a85ec53ULL; k^=k>>33; return k; }
  bool insert(U k){ if((n+1)*10>t.size()*7) grow(); U i=h(k)&mask; while(t[i]){ if(t[i]==k) return false; i=(i+1)&mask; } t[i]=k; n++; return true; }
  void grow(){ std::vector<U> o; o.swap(t); t.assign(o.size()*2,0); mask=t.size()-1; for(U k:o) if(k){ U i=h(k)&mask; while(t[i]) i=(i+1)&mask; t[i]=k; } }
};
// 層の集合の指紋：((A*64+B)<<40 | 番号) を splitmix64 で混ぜ、和と XOR を取る（並び順によらない）。reach_hash.py と同じ式。
static inline U mix64(U z){ z+=0x9e3779b97f4a7c15ULL; z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline U key(const uint8_t* a, const uint8_t* b){
  int A=0,B=0; for(int j=0;j<6;j++){A+=a[j];B+=b[j];}
  U idx=rank6(a,A)*N6(B)+rank6(b,B);
  return (((U)(A*49+B))<<35 | idx) + 1;
}
static inline void unkey(U k, uint8_t* a, uint8_t* b){
  k-=1; int blk=(int)(k>>35); U idx=k&((1ULL<<35)-1); int A=blk/49, B=blk%49;
  U ra=idx/N6(B), rb=idx%N6(B);
  auto un=[](U r,int m,uint8_t* x){ int s=0; for(int j=0;j<5;j++){ int v=0; while(true){ U c=Ncomp[5-j][m-s-v]; if(r<c) break; r-=c; v++; } x[j]=v; s+=v; } x[5]=m-s; };
  un(ra,A,a); un(rb,B,b);
}
int main(int argc,char**argv){
  double cap = argc>1? atof(argv[1]) : 1.3e9; int stopn = argc>2? atoi(argv[2]) : 0;
  for(int p=0;p<7;p++) for(int r=0;r<64;r++){ if(p==0){Ncomp[p][r]=(r==0);continue;} U c=1; for(int i=1;i<p;i++) c=c*(r+i)/i; Ncomp[p][r]=c; }
  { struct Ex{uint8_t x[6]; int m; U r;}; const Ex ex[]={{{0,0,0,0,0,1},1,0},{{0,0,0,0,1,0},1,1},{{1,0,0,0,0,0},1,5},{{0,0,0,0,0,24},24,0},{{24,0,0,0,0,0},24,118754},{{4,4,4,4,4,4},24,71970},{{1,2,3,4,5,6},21,16538}};
    for(const Ex& e:ex) if(rank6(e.x,e.m)!=e.r){ printf("RANK_SELFTEST_FAIL m=%d got=%llu want=%llu\n",e.m,(unsigned long long)rank6(e.x,e.m),(unsigned long long)e.r); return 4; }
    if(N6(24)!=118755ULL){ printf("N6_SELFTEST_FAIL\n"); return 4; } }
  std::vector<Set> L(49);
  L[48].init(1024); uint8_t a0[6]={4,4,4,4,4,4}, b0[6]={4,4,4,4,4,4}; L[48].insert(key(a0,b0));
  auto t0=std::chrono::steady_clock::now(); U total=0;
  printf("n\treachable\tterminal\tsame_layer_added\tseconds\thsum\thxor\n"); fflush(stdout);
  for(int n=48;n>=stopn;n--){
    auto t1=std::chrono::steady_clock::now();
    Set& S=L[n]; U term=0, added=0;
    // 同じ層の中を広げる: 表を走査しながら、新しく入った物も後で拾うために作業列を使う
    std::vector<U> work; work.reserve(S.n+16); for(U k:S.t) if(k) work.push_back(k);
    for(size_t w=0; w<work.size(); w++){
      uint8_t a[6],b[6]; unkey(work[w],a,b);
      int A=0,B=0; for(int j=0;j<6;j++){A+=a[j];B+=b[j];}
      if(A==0||B==0){ term++; continue; }
      for(int i=0;i<6;i++){ int k=a[i]; if(!k) continue;
        uint8_t na[6],nb[6]; memcpy(na,a,6); memcpy(nb,b,6); na[i]=0; int p=i;
        for(int s=0;s<k;s++){ p=(p+1)%14; if(p<6) na[p]++; else if(p>=7&&p<=12) nb[p-7]++; }
        bool extra=(p==6||p==13);
        int m=0; for(int j=0;j<6;j++) m+=na[j]+nb[j];
        U ck = extra? key(na,nb) : key(nb,na);
        if(m==n){ if(S.insert(ck)){ work.push_back(ck); added++; } }
        else { Set& T=L[m]; if(T.t.empty()) T.init(1024); T.insert(ck); }
      }
      if(S.n>cap){ printf("STOP layer %d exceeded cap (%llu)\n",n,(unsigned long long)S.n); return 3; }
    }
    total+=S.n;
    double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-t1).count();
    U hs=0,hx=0; for(U k:S.t) if(k){ U kk=k-1; U blk=kk>>35, idx=kk&((1ULL<<35)-1); U A=blk/49, B=blk%49; U v=mix64(((A*64+B)<<40)|idx); hs+=v; hx^=v; }
    printf("%d\t%llu\t%llu\t%llu\t%.1f\t%016llx\t%016llx\n",n,(unsigned long long)S.n,(unsigned long long)term,(unsigned long long)added,sec,(unsigned long long)hs,(unsigned long long)hx); fflush(stdout);
    std::vector<U>().swap(work); std::vector<U>().swap(S.t);
    for(int m=n-1;m>=0&&m>=n-8;m--){ if(L[m].n>cap){ printf("STOP layer %d exceeded cap before processing (%llu)\n",m,(unsigned long long)L[m].n); return 3; } }
  }
  printf("TOTAL\t%llu\t%.1f s\n",(unsigned long long)total,std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count());
}
