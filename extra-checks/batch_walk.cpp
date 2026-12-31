// Batch Section 3 walks over independent inputs. Each lane owns its workspace.
#include "walk_input.hpp"
#include <algorithm>
#include <charconv>
#include <cstring>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
using namespace std;
using U = uint32_t;
constexpr U C=tile_input::corners, E=tile_input::edges, NONE=~U(0);
struct Result {
    U order=0, token=0, vertices=0, cycles=0, switches=0, walked=0;
    bool pass=false;
};

Result replay(string file) {
    vector<U> d;
    if(!tile_input::read(file,d))return {};
    Result r;
    r.order=d[4]; r.token=d[5];
    const U *rc[4], *re[4], *q=d.data()+6;
    for(int g=0;g<4;g++){
        rc[g]=q; re[g]=q+C; q+=C+E;
        if(*max_element(rc[g],rc[g]+C)>=C || *max_element(re[g],re[g]+E)>=E) return {};
    }
    const U *lc=q, *le=q+C, *pc=le+E, *pe=pc+C;
    for(U e=0;e<E;e++) if(le[e]!=e || pe[e]>1) return {};
    // The left action fixes edges. Assign corner orbits in ascending
    // minimum-member order to preserve the scalar walker's switch order.
    vector<U> base(C,NONE), reps;
    for(U c=0;c<C;c++) if(base[c]==NONE){
        U y=c;
        for(U i=0;i<r.order;i++){
            if(y>=C || base[y]!=NONE || pc[y]!=pc[c] || pc[c]>1) return {};
            base[y]=reps.size()*E;
            y=lc[y];
        }
        if(y!=c) return {};
        reps.push_back(c);
    }
    const U a=r.token, b=a<2?2:0, size=reps.size()*E;
    vector<U> cyc(size,NONE), parent;
    vector<bool> flip(size), seen(size);
    auto step=[&](U z,U g){return base[rc[g][reps[z/E]]]+re[g][z%E];};
    for(U i=0;i<reps.size();i++) {
        U parity=pc[reps[i]];
        for(U e=0;e<E;e++) if(pe[e]==parity){
            r.vertices++;
            U x=i*E+e;
            if(parity || cyc[x]!=NONE) continue;
            U y=x;
            do {
                if(cyc[y]!=NONE) return {};
                cyc[y]=r.cycles;
                y=step(step(y,a),b);
            } while(y!=x);
            parent.push_back(r.cycles++);
        }
    }
    auto root=[&](U x){
        while(parent[x]!=x){parent[x]=parent[parent[x]]; x=parent[x];}
        return x;
    };
    for(U x=0;x<size;x++) if(cyc[x]!=NONE){
        U w=step(x,a), w2=step(step(w,b),b), other=step(w2,a^1);
        if(cyc[other]==NONE) return {};
        U A=root(cyc[x]), B=root(cyc[other]);
        if(A!=B){parent[A]=B; flip[w]=flip[w2]=true; r.switches++;}
    }
    // Keep both physical coordinates unreduced, even on the final step.
    U c=d[2], e=d[3], start=base[c]+e;
    do {
        U z=base[c]+e;
        if(seen[z] || pc[c]!=pe[e]) return r;
        seen[z]=true;
        U g=pc[c] ? (b ^ U(flip[z])) : a;
        if(!r.walked && g!=a) return r;
        c=rc[g][c]; e=re[g][e]; r.walked++;
    } while(base[c]+e!=start);
    r.pass=r.vertices==73483200/r.order && r.walked==r.vertices &&
           r.switches+1==r.cycles && c==d[2] && e==d[3];
    return r;
}

int main(int argc,char**argv){
    if(argc!=2 && argc!=3) return 2;
    U N=226;
    if(argc==3){
        const char *end=argv[2]+strlen(argv[2]);
        auto parsed=from_chars(argv[2],end,N);
        if(parsed.ec!=errc() || parsed.ptr!=end)return 2;
    }
    if(!N || N>7800) return 2;
    vector<Result> results(N);
    #pragma omp parallel for schedule(dynamic,1)
    for(int i=0;i<int(N);i++){
        results[i]=replay(string(argv[1])+"/"+to_string(i)+".bin");
        #pragma omp critical
        cerr<<i<<" "<<(results[i].pass?"PASS":"FAIL")<<endl;
    }
    cout<<"case,order,token,vertices,cycles,switches,walked,status\n";
    for(U i=0;i<N;i++){
        auto r=results[i];
        if(!r.pass) return 1;
        cout<<i<<','<<r.order<<','<<r.token<<','<<r.vertices<<','<<r.cycles
            <<','<<r.switches<<','<<r.walked<<",PASS\n";
    }
}
