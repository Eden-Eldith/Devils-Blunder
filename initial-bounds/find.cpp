#include<bits/stdc++.h>
using namespace std;
int label0[4096],p[12][12],path0[180],best=0; long long nc=0; mt19937 rng(23);
struct State{
 int a[12],mask;
 State move(int i)const{
  State t; t.mask=mask;
  for(int j=0;j<12;j++){
    t.a[j]=a[p[i][j]];
    if((i==8||i==9)&&p[i][j]!=j)t.mask^=1<<a[j];
    if((i==10||i==11)&&p[i][j]!=j)t.mask^=1<<a[j];
  }return t;
 }
};
using Mask=__uint128_t;
string fmt(int i){return string(1,"URDLFB"[i/2])+(i%2?"' ":" ");}
bool go(State s,Mask used,int d){
 if(d>best){best=d;cerr<<d<<" "<<nc<<endl;ofstream f("best");for(int j=0;j<2*d-2;j++) f<<fmt(path0[j]);f.close();if(!f)exit(2);}
 if(d==80)return true;
 if(++nc>3000000)return false;
 array<pair<int,int>,32> cand;int k=0;
 for(int a=0;a<8;a++){
 State t=s.move(a);
 for(int b=8;b<12;b+=2){
 int x=label0[t.move(b).mask];
 if((used>>x)&1)continue;
 for(int l=b;l<b+2;l++)cand[k++]={int(rng()%1000)-(x>=72?3000:0),a*12+l};
 }}
 sort(cand.begin(),cand.begin()+k);
 for(int i=0;i<k;i++){
 int a=cand[i].second/12,b=cand[i].second%12;
 State t=s.move(a).move(b);int x=label0[t.mask];
 path0[2*d-2]=a;path0[2*d-1]=b;
 if(go(t,used|(Mask(1)<<x),d+1))return true;
 }return false;
}
int main(){
 ifstream f("data");
 for(int i=0;i<4096;i++){
   int &x=label0[i];
   if(!(f>>x) || (__builtin_parity(i) ? x!=-1 : (x<0 || x>=80))) return 2;
 }
 for(auto &r:p){
   unsigned seen=0;
   for(int &x:r){
     if(!(f>>x) || x<0 || x>=12 || (seen&(1u<<x)))return 2;
     seen|=1u<<x;
   }
 }
 if(!(f>>ws).eof())return 2;
State s{};iota(s.a,s.a+12,0);for(int i=0;i<30;i++){nc=0;if(go(s,Mask(1)<<label0[0],1))return 0;}
 return 1;
}
