"""Exhaustive cycle-type bound for the paired U,R / F,B,D,L seed format."""
from collections import Counter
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


def layer_periods(cycles):
    """Check one signed permutation of each eligible edge type directly."""
    # Put the net flip on the closing edge of each cycle. The period
    # argument in Section 8 applies to every placement of the flips.
    target = []
    flips = 0
    for length, residue in cycles:
        start = len(target)
        target.extend([*range(start+1,start+length),start])
        flips |= residue << start
    assert len(target)==12 and flips.bit_count()%2==0
    def turn(bits):
        return flips ^ sum(((bits>>i)&1)<<j for i,j in enumerate(target))
    unseen = {x for x in range(4096) if x.bit_count()%2==0}
    periods = Counter()
    while unseen:
        start = unseen.pop()
        x, length = turn(start), 1
        while x != start:
            unseen.remove(x)
            x, length = turn(x), length+1
        periods[length]+=1
    return periods


def facts():
    eligible = [(c, a, e, b) for c,a in types(8,3) for e,b in types(12,2) if lcm(c,e)==1260]
    assert {(c,e) for c,a,e,b in eligible} == {(45,28)}
    assert {tuple(k for k,j in b) for c,a,e,b in eligible} == {(1,2,2,7)}
    edge_types = {b for _,_,_,b in eligible}
    for b in edge_types:
        assert (2,1) in b  # the transposition with odd net flip
        assert layer_periods(b)=={4:8,28:72}
    # Fourth power fixes each short-cycle coordinate and acts as a signed
    # seven-cycle on the rest. Five free bits and one seven-cycle bit,
    # with one constraint for even orientation parity.
    small = 2**(5+1-1)
    assert small == 32
    layers = small//4 + (2048-small)//28
    assert layers == 80
    print('Corner and edge orders', (45,28))
    print('Distinct eligible edge types',len(edge_types))
    print('Edge cycle lengths 1 2 2 7, orientations fixed by fourth power',small)
    print('Exactly',layers,'layers (8 of size 4, 72 of size 28), hence at least',2*(layers+1),'turns with a repeated layer')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions')
    facts()
