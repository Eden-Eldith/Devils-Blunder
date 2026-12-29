order[gens_] := GroupOrder[PermutationGroup[PermutationCycles /@ gens]];
signed[x_] := {x,Ordering[x]};
genOrders = Flatten[Table[order[{r[[u]],s[[s]]}],
  {u,signed[up]},{r,signed[rt]},{s,{up,rt}}]];
(* Each of these conjugates of a commutator belongs to the derived group. *)
p = rt[[up]]; q = rt[[rt]];
comm = q[[p[[Ordering[q][[Ordering[p]]]]]]];
conjugate[a_,b_] := b[[a[[Ordering[b]]]]];
witnesses = Nest[Union[#,conjugate[#,p]& /@ #,conjugate[#,q]& /@ #]&, {comm},4];
groupsResult = {order[ops],order[{up,rt,dn,lt}],GroupOrder[kGroup],
  genOrders,order[witnesses],Count[#-id,Except[0]]& /@ (#[[#]]& /@ ops),
  And@@Flatten[Table[d[[s]] == s[[d]],{pair,{{up,dn},{rt,lt}}},
      {d,{Last[pair]}},{s,signed[First[pair]]}]]};
