// Independent breadth-first reference for small initial positions (<=24 stones).
// No production headers, deltas, rank code, or layer/pair algorithm are used.
#include <array>
#include <algorithm>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <stdexcept>
#include <unordered_set>
#include <vector>
#include <iomanip>
#include <sstream>
using U=uint64_t;
using Board=std::array<int,12>;
namespace fs=std::filesystem;
U pack(const Board& b){U id=0;for(int i=0;i<12;++i)id|=U(b[i])<<(5*i);return id;}
Board unpack(U id){Board b{};for(int i=0;i<12;++i)b[i]=(id>>(5*i))&31;return b;}
int sum(const Board& b,int from,int to){return std::accumulate(b.begin()+from,b.begin()+to,0);}
U choose(int n,int k){if(k<0||n<k)return 0;U v=1;for(int j=1;j<=k;++j)v=v*(n-j+1)/j;return v;}
U rank_slow(const Board& b,int from,int m){U r=0;for(int j=0;j<5;++j){for(int v=0;v<b[from+j];++v)r+=choose(m-v+4-j,4-j);m-=b[from+j];}return r;}
std::string two(int v){std::ostringstream s;s<<std::setw(2)<<std::setfill('0')<<v;return s.str();}
int main(int argc,char**argv){try{
    if(argc!=4)throw std::runtime_error("usage: reach_oracle initial minimum output-directory");
    int initial=std::stoi(argv[1]),minimum=std::stoi(argv[2]);if(initial<1||initial>2||minimum<0||minimum>12*initial)throw std::runtime_error("unsupported oracle range");
    fs::path root=argv[3];fs::create_directories(root);Board first{};first.fill(initial);
    std::vector<U> queue{pack(first)};std::unordered_set<U> seen{queue[0]};U moves=0,terminal=0;
    for(size_t head=0;head<queue.size();++head){Board b=unpack(queue[head]);if(!sum(b,0,6)||!sum(b,6,12)){++terminal;continue;}
        for(int hole=0;hole<6;++hole){if(!b[hole])continue;++moves;std::array<int,14> ring{};for(int j=0;j<6;++j){ring[j]=b[j];ring[j+7]=b[j+6];}int k=ring[hole],at=hole;ring[hole]=0;
            for(int j=0;j<k;++j){at=(at+1)%14;++ring[at];}
            Board c{};for(int j=0;j<6;++j){c[j]=ring[j];c[6+j]=ring[j+7];}if(sum(c,0,12)<minimum)continue;
            if(at!=6&&at!=13)for(int j=0;j<6;++j)std::swap(c[j],c[6+j]);U key=pack(c);if(seen.insert(key).second)queue.push_back(key);
        }
    }
    seen.clear();seen.rehash(0);std::map<std::pair<int,int>,std::vector<U>> groups;
    for(U key:queue){auto b=unpack(key);int A=sum(b,0,6),B=sum(b,6,12);groups[{A,B}].push_back(rank_slow(b,0,A)*choose(B+5,5)+rank_slow(b,6,B));}
    for(auto& [ab,ids]:groups){auto [a,b]=ab;std::sort(ids.begin(),ids.end());if(std::adjacent_find(ids.begin(),ids.end())!=ids.end())throw std::runtime_error("oracle rank collision");auto dir=root/("n"+two(a+b));fs::create_directories(dir);std::ofstream f(dir/("A"+two(a)+"_B"+two(b)+".u64"),std::ios::binary); // Linux x86-64, explicit little-endian serialization
        std::array<unsigned char,8> out{};for(U id:ids){for(int j=0;j<8;++j)out[j]=id>>(8*j);f.write(reinterpret_cast<const char*>(out.data()),8);}f.close();if(!f)throw std::runtime_error("oracle write failed");}
    std::cout<<"oracle initial="<<initial<<" min="<<minimum<<" positions="<<queue.size()<<" terminal="<<terminal<<" considered_moves="<<moves<<" blocks="<<groups.size()<<'\n';return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}}
