// Build Section 3's cycle on one whole tile, then walk it on the real group element.
#include "walk_input.hpp"
#include <cstdio>
#include <vector>
#include <cstdint>
#include <algorithm>
using namespace std; typedef uint32_t u32;
u32 nC,nE,O; vector<u32> d; const u32 *rc[4],*re_[4],*lc,*le,*pc,*pe;
inline u32 R(u32 x,int g){return rc[g][x/nE]*nE+re_[g][x%nE];}
inline u32 canon(u32 x){u32 b=x,y=x;for(u32 i=1;i<O;i++){y=lc[y/nE]*nE+le[y%nE];b=min(b,y);}return b;}
inline int odd(u32 x){return pc[x/nE];}
vector<u32> p; u32 fnd(u32 a){while(p[a]!=a){p[a]=p[p[a]];a=p[a];}return a;}
int main(int c,char**v){
 if(c!=2 || !tile_input::read(v[1],d)) return 2;
 nC=d[0];nE=d[1];u32 start=d[2]*nE+d[3];O=d[4];int tok=d[5];u32*q=&d[6];
 for(int g=0;g<4;g++){rc[g]=q;q+=nC;re_[g]=q;q+=nE;} lc=q;q+=nC;le=q;q+=nE;pc=q;q+=nC;pe=q;
 u32 T=(u32)nC*nE; const u32 NO=~0u;
 // even vertices use generator a (contains the protected edge), odd vertices use generator b, switch b-squares
 int a=tok,b=tok<2?2:0,ai=a^1,bi=b^1;
 vector<u32> cyc(T,NO); vector<bool> flip(T,false),seen(T,false); u32 nc=0,verts=0,nev=0;
 for(u32 x=0;x<T;x++){ if(pc[x/nE]!=pe[x%nE]||canon(x)!=x)continue; verts++; if(odd(x))continue; nev++;
   if(cyc[x]!=NO)continue;
   u32 y=x;
   do{if(cyc[y]!=NO)return 1;cyc[y]=nc;y=canon(R(canon(R(y,a)),b));}while(y!=x); nc++; }
 if(verts!=73483200/O || nev*2!=verts || !nc)return 1;
 p.resize(nc);for(u32 i=0;i<nc;i++)p[i]=i; u32 sw=0;
 for(u32 x=0;x<T;x++){ if(cyc[x]==NO)continue; // even x, source odd w=x*a
   u32 w=canon(R(x,a)), w2=canon(R(canon(R(w,b)),b)); u32 e2=canon(R(w2,ai));
   if(cyc[e2]==NO)return 1;
   u32 A=fnd(cyc[x]),B=fnd(cyc[e2]); if(A!=B){p[A]=B;flip[w]=flip[w2]=true;sw++;} }
 if(sw+1!=nc)return 1;
 // physical walk: 'k' is the true cube element, never reduced
 u32 k=start,n=0; bool dup=false;
 do{ u32 z=canon(k); if(seen[z]){dup=true;break;} seen[z]=true; n++;
     k = odd(k)? R(k,flip[z]?bi:b) : R(k,a); }while(canon(k)!=canon(start));
 printf("%-10s vertices %u cycles %u switches %u | walked %u, repeats %s, all visited %s, product exactly identity %s\n",v[1],verts,nc,sw,n,dup?"YES":"no",n==verts?"yes":"NO",k==start?"yes":"NO");
 return (!dup && n==verts && k==start) ? 0 : 1;
}
