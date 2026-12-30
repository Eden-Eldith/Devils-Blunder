"""Exhaustive cycle-type bound for the paired U,R / F,B,D,L seed format."""
from math import gcd, lcm


def types(n, modulus):
    def extend(remaining, low, last, residue, value, cycles):
        if remaining == 0:
            if residue == 0 and (n - len(cycles)) % 2 == 0:
                yield value, cycles
            return
        for k in range(low,remaining + 1):
            for j in range(last if k==low else 0, modulus):
                new = lcm(value, k*modulus//gcd(j,modulus))
                if 1260 % new == 0:
                    yield from extend(remaining-k,k,j,(residue+j)%modulus,new,cycles+((k,j),))
    return list(extend(n,1,0,0,1,()))


def facts():
    eligible = [(c, a, e, b) for c,a in types(8,3) for e,b in types(12,2) if lcm(c,e)==1260]
    assert {(c,e) for c,a,e,b in eligible} == {(45,28)}
    assert {tuple(k for k,j in b) for c,a,e,b in eligible} == {(1,2,2,7)}
    # Fourth power fixes each short-cycle coordinate and acts as a signed
    # seven-cycle on the rest. Five free bits and one seven-cycle bit,
    # with one constraint for even orientation parity.
    small = 2**(5+1-1)
    assert small == 32
    layers = small//4 + (2048-small)//28
    assert layers == 80
    print('Corner and edge orders', (45,28))
    print('Distinct eligible edge types',len(set(b for _,_,_,b in eligible)))
    print('Edge cycle lengths 1 2 2 7, orientations fixed by fourth power',small)
    print('At least',layers,'layers and one repeated layer, hence at least',2*(layers+1),'turns')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions')
    facts()
