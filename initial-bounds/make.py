from outer import *
o=orbits(h)
orbs=sorted(set(o.values()),key=sorted)
with open('data','w') as f:
    for i in range(4096):
        s=frozenset(E[j] if i>>j&1 else other[j] for j in range(12))
        print(orbs.index(o[s]) if s in o else -1,file=f)
    for p in [U,R,D,L,F,B]:
        for t in [p,p**-1]:
            a=[(~t)(i) for i in E]
            print(*[E.index(i) if i in E else other.index(i) for i in a],file=f)
print('rare', [i for i,s in enumerate(orbs) if list(o.values()).count(s)==4])
