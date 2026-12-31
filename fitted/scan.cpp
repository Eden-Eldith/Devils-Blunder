// CPU terminal evaluator. No previous seed or prefix ranking is read here.
// Row-major uint8 permutations of 24 edge and 24 corner stickers.
#include <array>
#include <iostream>
#include <fstream>
#include <numeric>
#include <vector>
#include <algorithm>
#include <cassert>
using namespace std;
using P=array<unsigned char,48>;
P t[32];
P mul(const P& a,const P& b){P c;for(int i=0;i<48;i++) c[i]=b[a[i]];return c;}
int orientation(const P& p){int m=0;for(int i=0;i<12;i++)m|=(p[i]>=12)<<i;return m;}
#if defined(__AVX512VBMI__) && defined(__AVX512BW__) && !defined(PORTABLE)
#include <immintrin.h>
// Exact order by binary powers, 48 sticker positions per vector.
inline __m512i compose(__m512i x,__m512i y){return _mm512_permutexvar_epi8(x,y);}
inline __m512i square(__m512i x){return compose(x,x);}
inline bool same(__m512i x,__m512i y){return !(_mm512_cmpneq_epu8_mask(x,y)&0xffffffffffffULL);}
inline __m512i load(const P &p){return _mm512_maskz_loadu_epi8(0xffffffffffffULL,p.data());}
inline bool good(__m512i a,__m512i id){
 auto b=square(a), c=compose(a,b), d=square(c), e=square(d);
 auto x=compose(e,square(e)); //36
 auto y=compose(x,square(square(x))); //180
 if(same(y,id))return false;
 auto z=compose(y,compose(square(y),square(square(y))));
 if(!same(z,id))return false;
 auto v=compose(e,compose(square(e),square(square(e)))); //84
 auto j=compose(v,square(v)); //252
 auto k=compose(v,square(square(v))); //420

 auto half=compose(square(c),c); //9
 auto r=compose(half,compose(square(half),square(square(half)))); //63
 auto u=square(compose(r,square(square(r))));
 return !same(j,id)&&!same(k,id)&&!same(u,id);
}
inline bool accepts(const P& p, const P& id){return good(load(p),load(id));}
#else
int ord(const P& p){
 unsigned long long seen=0; int o=1;
 for(int i=0;i<48;i++) if(!(seen>>i&1)){
    int j=i,n=0;do{seen|=1ULL<<j;n++;j=p[j];}while(j!=i);
    if(1260%n)return 0;
    o=lcm(o,n);
 }
 return o;
}
inline bool accepts(const P& p,const P&){return ord(p)==1260;}
#endif
bool covers(const P& p,const int* xs,int n){
 // h acts on 12-bit selections by a permutation followed by bit flips.
 int mask=0,lo[64]={},hi[64]={};
 for(int i=0;i<12;i++){
    int b=1<<(p[i]%12); if(p[i]>=12)mask|=b;
    for(int j=0;j<64;j++)if(j>>(i%6)&1)(i<6?lo[j]:hi[j])|=b;
 }
 unsigned char seen[4096]={};int size=0;
 for(int k=0;k<n;k++){
    int j=xs[k]; if(seen[j])continue;
    do{seen[j]=1;size++;j=mask^lo[j&63]^hi[j>>6];}while(j!=xs[k]);
 }
 return size==2048;
}
#ifdef NDEBUG
#error Enable assertions to check the scan inputs
#endif
int main(int argc,char** argv){
 if(argc!=2)return 2;
 ifstream f("perms.bin",ios::binary);
 if(!f.read((char*)t,sizeof t) || f.peek()!=EOF)return 2;
 // Cycle following and the mask orbit both require genuine permutations.
 // The first and second groups of twelve addresses are paired edge stickers.
 for(const auto& p:t){
   bool seen[48]={};
   for(int i=0;i<48;++i){
     int j=p[i];
     if(j>=48 || seen[j] || ((i<24)!=(j<24)))return 2;
     seen[j]=true;
   }
   for(int i=0;i<12;++i)if(p[i+12]!=(p[i]+12)%24)return 2;
   if(__builtin_parity(orientation(p)))return 2;
 }
 ifstream g(string(argv[1])+".bin",ios::binary);vector<unsigned char>w((istreambuf_iterator<char>(g)),{});
 if(!g || w.size()!=300 || *max_element(w.begin(),w.end())>=32)return 2;
 vector<P> prefix(1);iota(prefix[0].begin(),prefix[0].end(),0);
 vector<int> roots;for(int m:w){roots.push_back(orientation(prefix.back()));prefix.push_back(mul(prefix.back(),t[m]));}
 int limit=260;
 vector<vector<vector<int>>> found(limit+1);
 long long tested=0,qualified=0;
 struct Tail{P product;array<int,5> intermediate;array<int,6> moves;int n;};
 // Store relative orientation in inverse-frame form, map it through prefix.
 vector<Tail> tabs;
 for(int depth=3;depth<=6;depth++){
   const size_t expected[]={10736,101224,27024,324288};
   ifstream file("p"+to_string(depth),ios::binary|ios::ate);
   if(!file || file.tellg()!=streamoff(depth*expected[depth-3]))return 2;
   file.seekg(0);
   unsigned char ids[6];
   while(file.read((char*)ids,depth)){
     if(*max_element(ids,ids+depth)>=32)return 2;
     Tail r{};r.n=depth;r.product=prefix[0];
     for(int j=0;j<depth;j++){r.moves[j]=ids[j];r.product=mul(r.product,t[ids[j]]);if(j+1<depth)r.intermediate[j]=orientation(r.product);}
     tabs.push_back(r);
   }
 }
 assert(tabs.size()==463272);
 #pragma omp parallel for schedule(dynamic) reduction(+:tested,qualified)
 for(int n=74;n<=limit;n++){
   int xs[512];copy_n(roots.data(),n,xs);xs[n]=orientation(prefix[n]);
   int lookup[4096];
   for(int mask=0;mask<4096;mask++){
     int q=0;for(int j=0;j<12;j++)q|=((mask>>(prefix[n][j]%12))&1)<<j;
     lookup[mask]=q^xs[n];
   }
   for(size_t off=0;off<tabs.size();off+=256){
     P term[256];int ids[256],cnt=0;
     for(int k=off;k<min(off+256,tabs.size());k++){
       const auto&r=tabs[k];
       if(n+r.n<80||r.moves[0]%8==(w[n-1]%8^1)||r.moves[r.n-1]%8==(w[0]%8^1))continue;
       term[cnt]=mul(prefix[n],r.product);ids[cnt++]=k;
     }
     tested+=cnt;
     for(int u=0;u<cnt;u++)if(accepts(term[u],prefix[0])){
       qualified++;const auto&r=tabs[ids[u]];
       for(int j=1;j<r.n;j++)xs[n+j]=lookup[r.intermediate[j-1]];
       if(covers(term[u],xs,n+r.n)){
         vector<int> rec{n};for(int j=0;j<r.n;j++)rec.push_back(r.moves[j]);
         found[n].push_back(rec);
       }
     }
   }
 }
 vector<vector<int>> all;
 for(auto &group:found)for(auto& rec:group)all.push_back(rec);
 sort(all.begin(),all.end(),[](auto&a,auto&b){int x=a[0]+a.size(),y=b[0]+b.size();return x==y?a<b:x<y;});
 cout<<"evaluated "<<tested<<" order1260 "<<qualified<<endl;
 for(auto &rec:all){cout<<"hit";for(auto x:rec)cout<<" "<<x;cout<<endl;}
}
