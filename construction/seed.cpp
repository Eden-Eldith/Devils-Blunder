#include <array>
#include <random>
#include <iostream>
#include <fstream>
#include <algorithm>
#include <cstring>
#include <numeric>
#include <vector>
using namespace std;
using P = array<unsigned char,54>;
P moves[12];
int main(){
 ifstream f("moves",ios::binary);f.read((char*)moves,sizeof moves);
 mt19937 gen(43991);int L=7800;
 for(int q=0;q<1047;q++){
 P p;for(int i=0;i<54;i++)p[i]=i;
 vector<unsigned char> word(2*L);
 int last=-1;
 for(int i=0;i<L;i++){
 int a=gen()%4,b;
 do b=4+gen()%8;while((b^1)==last|| (i==L-1&& (b^1)==word[1]));
 last=b;word[2*i]=a;word[2*i+1]=b;
 P t; for(int j=0;j<54;j++)t[j]=p[moves[a][moves[b][j]]];p=t;
 }
 bool used[54]={};int ord=1;
 for(int i=0;i<54;i++)if(!used[i]){int n=0;for(int j=i;!used[j];j=p[j])used[j]=true,n++;ord=lcm(ord,n);}
 if(ord==1260){cout<<q<<endl;ofstream o("found.bin",ios::binary);o.write((char*)word.data(),word.size());return 0;}
 }
}
