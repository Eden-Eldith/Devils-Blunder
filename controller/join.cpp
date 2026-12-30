// Meet two layered paths on the 11 moving edges. Read all operators from Python.
#include <algorithm>
#include <array>
#include <cstdint>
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
thread_local L localA=0, remaining=~L(0);
// Optional matched budget. Distribute leaves over four-pair subtrees in
// deterministic order so worker scheduling cannot change the selected paths.
static inline L quota(L budget,L n,L i) {
    return budget ? budget/n + (i < budget%n) : ~L(0);
}
vector<Link> links;
State readState(){
    U m; cin>>m;
    alignas(16) uint8_t s[16]={}; for(int i=12;i<16;i++) s[i]=i;
    for(int j=0;j<12;j++){int a;cin>>a; s[j]=a;}
    return {_mm_load_si128(reinterpret_cast<const V*>(s)),m};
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
                if((++localA % 256)==0 && __atomic_add_fetch(&seenA,256,__ATOMIC_RELAXED)>mask*3/4){
                    #pragma omp critical(limit_message)
                    {cerr<<"table limit"<<endl;std::_Exit(3);}
                }
                add(hashkey(y,used|bit),next);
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
                visits++;
                L h=hashkey(y,full^used);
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
int main(int argc,char **argv){
    if(!(cin>>n>>depthA) || n<9 || n>29)return 2;
    depthB=n+1-depthA;
    full=(1u<<n)-1;
    for(auto &x:act)x=readState();
    start=readState();
    for(auto &x:finish)x=readState();
    for(int i=0;i<4096;i++){
        cin>>layer[i];auto op=readState();canon[i]=op.p;norm[i]=op.m;
    }
    if(!cin||depthA<5||depthB<5||depthA>15||depthB>15)return 2;
    vector<State> a,b;
    vector<L> ap,bp;
    vector<U> as,bs;
    forward(start,0,0,0,a,ap,as,4);
    for(int q=0;q<4;q++)backward(finish[q],0,0,0,q,b,bp,bs,4,seenB);
    if(a.empty()||b.empty()){cerr<<"empty frontier\n";return 0;}
    int bits=argc>1?atoi(argv[1]):25;
    if(bits<16||bits>28 || omp_get_max_threads()*256ULL >= (1ULL<<(bits-2)))return 2;
    L budget=argc>2?stoull(argv[2]):0;
    table.resize(1ULL<<bits);
    mask=table.size()-1;
    L countA=0;
    #pragma omp parallel reduction(+:countA)
    {
        #pragma omp for schedule(dynamic,1)
        for(int i=0;i<(int)a.size();i++){
            remaining=quota(budget,a.size(),i);
            forward(a[i],as[i],4,ap[i],a,ap,as,-1);
        }
        countA+=localA;
    }
    L total=0;
    #pragma omp parallel for schedule(dynamic,1) reduction(+:total)
    for(int i=0;i<(int)b.size();i++){
        remaining=quota(2*budget,b.size(),i);
        backward(b[i],bs[i],4,bp[i]>>2,bp[i]&3,b,bp,bs,-1,total);
    }
    cerr<<countA<<" "<<total<<" "<<links.size()<<endl;
    for(auto &x:links)cout<<x.a<<" "<<x.b<<" "<<x.q<<"\n";
}
