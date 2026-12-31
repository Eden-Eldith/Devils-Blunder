if not __debug__:
    raise SystemExit("Verification requires assertions")
from itertools import product
from math import lcm
from sympy.combinatorics import Permutation as P, PermutationGroup as Group
# Face boards: indices go across columns, then down rows.
faces='URFDLB'
def pos(f,i):
    u,v=i%3-1,1-i//3
    return [(u,1,-v),(1,v,-u),(u,v,1),(u,-1,v),(-1,v,u),(-u,v,-1)][f]
S=[(pos(f,i),pos(f,4)) for f in range(6) for i in range(9)]
def rot(x,n):
    a,b,c=x; d,e,f=n; t=a*d+b*e+c*f
    return (d*t+b*f-c*e,e*t+c*d-a*f,f*t+a*e-b*d)
def turn(n):
    return P([S.index((rot(x,n),rot(y,n))) if sum(i*j for i,j in zip(x,n))==1 else k for k,(x,y) in enumerate(S)])
U,R,F,D,L,B=ops=[turn(pos(f,4)) for f in range(6)]
h=R*U**2*D**-1*B*D**-1
K=Group(U,R)
G=Group(*ops)
if __name__=="__main__":
    print(G.order(),K.order(),h.order(),h.cycle_structure,(U*R).order())
    for p in (2,3,5,7):print(p,(h**(1260//p)).cycle_structure)
    for a,b in product((1,-1),repeat=2):print(a,b,Group(U**a*R**b,U**2,R**2).order())
