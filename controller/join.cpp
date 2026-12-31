// Meet two layered paths on the 11 moving edges. Read all operators from Python.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <charconv>
#include <cstring>
#include <iostream>
#include <vector>
#include <immintrin.h>
#include <omp.h>
using namespace std;
using U=uint32_t;
using L=uint64_t;
using V=__m128i;
struct State { V p; U m; };
struct Entry { L key, path; };
struct Link { L a,b; int q; };
U layer[4096], norm[4096], full;
V canon[4096];
State act[32], start, finish[4];
int n, depthA, depthB;
vector<Entry> table;
L mask, seenA, seenB;
// The largest target needs 2^28 logical slots. Partition by other hash bits
// to keep a single 1 GiB table resident. Test builds may lower the ceiling.
#ifndef RESIDENT_BITS
#define RESIDENT_BITS 26
#endif
static_assert(RESIDENT_BITS>=16 && RESIDENT_BITS<=28);
L partitionMask, activePartition;
inline bool inPartition(L h){ return ((h>>32)&partitionMask)==activePartition; }
thread_local L localA=0, remaining=~L(0);
// Optional matched budget. Distribute leaves over four-pair subtrees in
// deterministic order so worker scheduling cannot change the selected paths.
static inline L quota(L budget,L n,L i) {
    return budget ? budget/n + (i < budget%n) : ~L(0);
}
vector<Link> links;
State readState(){
    U m, seen=0;
    if(!(cin>>m) || m>=4096) throw invalid_argument("invalid flip mask");
    alignas(16) uint8_t s[16]={}; for(int i=12;i<16;i++) s[i]=i;
    for(int j=0;j<12;j++){
        int a;
        if(!(cin>>a) || a<0 || a>=12 || (seen & (1U<<a)))
            throw invalid_argument("expected a permutation of the 12 edges");
        seen|=1U<<a;
        s[j]=a;
    }
    return {_mm_load_si128(reinterpret_cast<const V*>(s)),m};
}
template<class T> void number(const char* arg,T& x){
    const char* end=arg+strlen(arg);
    auto result=from_chars(arg,end,x);
    if(result.ec!=errc() || result.ptr!=end) throw invalid_argument("invalid search budget");
}
static inline U flip(V p,U bits){
    // The labels of the four changing edge stickers give the toggle mask.
    U v=0;
    while(bits){int j=__builtin_ctz(bits);bits&=bits-1;v|=1u<<reinterpret_cast<const unsigned char*>(&p)[j];}
    return v;
}
static inline L hashkey(State x,U used){
    V v=_mm_shuffle_epi8(canon[x.m],x.p);
    L a=_mm_cvtsi128_si64(v),b=_mm_extract_epi64(v,1);
    L h=(a*0xd6e8feb86659fd93ULL)^(b*0xdd268dbcaac55037ULL)^
        (((L(used)<<12)|norm[x.m])*0x9e3779b97f4a7c15ULL);
    h^=h>>29; h*=0xbf58476d1ce4e5b9ULL; h^=h>>31;
    return h|1ULL<<63;
}
static inline void add(L h,L path){
    L j=h&mask;
    for(;;j=(j+1)&mask){
        L old=__atomic_load_n(&table[j].key,__ATOMIC_RELAXED);
        if(!old && __atomic_compare_exchange_n(&table[j].key,&old,h,false,
              __ATOMIC_RELAXED,__ATOMIC_RELAXED)){
            table[j].path=path;
            return;
        }
    }
}
void forward(State x,U used,int d,L path,vector<State>& tasks,vector<L>& keys,vector<U>& sets,int split){
    if(d==split){
        tasks.push_back(x); keys.push_back(path);sets.push_back(used);
        return;
    }
    for(int a=0;a<8;a++){
        int k=(a&3)+8*(a/4);
        U m=x.m^flip(x.p,act[k].m);
        U bit=layer[m];
        if(!(bit & ~used))continue;
        for(int z:{k,k+4}){
            if(!remaining)return;
            State y{_mm_shuffle_epi8(x.p,act[z].p),m};
            L next=(path<<4)|z;
            if(d+1==depthA){
                --remaining;
                L h=hashkey(y,used|bit);
                if(!inPartition(h))continue;
                if((++localA % 256)==0 && __atomic_add_fetch(&seenA,256,__ATOMIC_RELAXED)>mask*3/4){
                    #pragma omp critical(limit_message)
                    {cerr<<"table limit"<<endl;std::_Exit(3);}
                }
                add(h,next);
            }else forward(y,used|bit,d+1,next,tasks,keys,sets,split);
        }
    }
}
void backward(State x,U used,int d,L path,int q,vector<State>& tasks,vector<L>& keys,vector<U>& sets,int split,L &visits){
    if(d==split){
        tasks.push_back(x);keys.push_back((path<<2)|q);sets.push_back(used);
        return;
    }
    for(int a:{16,24}){
        U m=x.m^flip(x.p,act[a].m);
        U bit=layer[m];
        if(!(bit & ~used))continue;
        for(int k=a;k<a+8;k++){
            if(!remaining)return;
            State y{_mm_shuffle_epi8(x.p,act[k].p),m};
            L next=(path<<4)|(k-16);
            if(d+1==depthB){
                --remaining;
                L h=hashkey(y,full^used);
                if(!inPartition(h))continue;
                visits++;
                for(L j=h&mask;table[j].key;j=(j+1)&mask){
                    if(table[j].key==h){
                        #pragma omp critical
                        links.push_back({table[j].path,next,q});
                    }
                }
            }else backward(y,used|bit,d+1,next,q,tasks,keys,sets,split,visits);
        }
    }
}
int main(int argc,char **argv) try {
    int bits=25;
    L budget=0;
    if(argc>3) return 2;
    if(argc>1) number(argv[1],bits);
    if(argc>2) number(argv[2],budget);
    if(bits<16||bits>28 || omp_get_max_threads()*256ULL >= (1ULL<<(min(bits,RESIDENT_BITS)-2)) ||
       budget>~L(0)/2)return 2;
    if(!(cin>>n>>depthA) || n<9 || n>29 || depthA<5 || depthA>15)return 2;
    depthB=n+1-depthA;
    if(depthB<5||depthB>15)return 2;
    full=(1u<<n)-1;
    for(auto &x:act)x=readState();
    // The two inner loops reuse these masks for an entire group of actions.
    for(int i=0;i<16;i++){
        if(act[i].m!=act[i&~4].m || act[16+i].m!=act[16+(i&8)].m)
            throw invalid_argument("inconsistent action masks");
    }
    start=readState();
    for(auto &x:finish)x=readState();
    U covered=0;
    for(int i=0;i<4096;i++){
        U bit;
        if(!(cin>>bit) || bit>full || (bit&(bit-1)))return 2;
        covered|=bit;
        layer[i]=bit;auto op=readState();canon[i]=op.p;norm[i]=op.m;
    }
    if(covered!=full || !(cin>>ws).eof())return 2;
    vector<State> a,b;
    vector<L> ap,bp;
    vector<U> as,bs;
    forward(start,0,0,0,a,ap,as,4);
    for(int q=0;q<4;q++)backward(finish[q],0,0,0,q,b,bp,bs,4,seenB);
    if(a.empty()||b.empty()){cerr<<"0 0 0\n";return 0;}
    const int resident=min(bits,RESIDENT_BITS);
    table.resize(1ULL<<resident);
    mask=table.size()-1;
    partitionMask=(1ULL<<(bits-resident))-1;
    L countA=0,total=0;
    // Equal keys always enter the same pass. Replay each subtree's original
    // quota in every pass, consuming budget before the partition filter.
    // Count only retained leaves, so every selected path counts exactly once.
    for(activePartition=0;activePartition<=partitionMask;++activePartition){
        if(activePartition)fill(table.begin(),table.end(),Entry{});
        seenA=0;
        #pragma omp parallel reduction(+:countA)
        {
            localA=0;
            #pragma omp for schedule(dynamic,1)
            for(int i=0;i<(int)a.size();i++){
                remaining=quota(budget,a.size(),i);
                forward(a[i],as[i],4,ap[i],a,ap,as,-1);
            }
            countA+=localA;
        }
        #pragma omp parallel for schedule(dynamic,1) reduction(+:total)
        for(int i=0;i<(int)b.size();i++){
            remaining=quota(2*budget,b.size(),i);
            backward(b[i],bs[i],4,bp[i]>>2,bp[i]&3,b,bp,bs,-1,total);
        }
    }
    cerr<<countA<<" "<<total<<" "<<links.size()<<endl;
    for(auto &x:links)cout<<x.a<<" "<<x.b<<" "<<x.q<<"\n";
}catch(const exception& err){
    cerr<<err.what()<<'\n';
    return 2;
}
