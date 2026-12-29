(* Symbolic checks for the local identities in Sections 3 and 4.
   {v,a,w} denotes the path product t_v^-1 h^a t_w. Joining at w
   cancels t_w t_w^-1. Exponents are taken modulo 1260. *)
join[{v_,a_,w_},{w_,b_,z_}] := {v,Expand[a+b],z};
reverse[{v_,a_,w_}] := {w,-a,v};
around = {{va,a,vb},{vb,b,vc},{vc,c,vd},{vd,d,va}};
{ab,bc,cd,da} = around;
ad = reverse[da]; cb = reverse[bc];
switchDelta = ab[[2]] + cd[[2]] - ad[[2]] - cb[[2]];
square = Fold[join,around];
(* Suppress the interiors of the two remaining paths B -> A, D -> C.
   Swapping destinations must give one directed cycle on the endpoints. *)
before = {2,1,4,3};
cycleAfter = PermutationCycles[ReplacePart[before,{1->before[[3]],3->before[[1]]}]];
(* In the transfer sum, pairing a permutation with a transposition
   suffices for reindexing. Its image kills every commutator. *)
transfer = Expand[(a+c)+(b+d)-(a+b)-(d+c)] == 0 &&
           Expand[-a-b+a+b] == 0;
symbolicResult = {
  join[join[ab,bc],cd] === join[ab,join[bc,cd]],transfer,
  square === {va,switchDelta,va}, cycleAfter === Cycles[{{1,4,3,2}}],
  Expand[(switchDelta /. d -> 1260 k-a-b-c)-1260 k] === 0,
  (* Forward cut: a+b = 1260 k. Reverse cut: -a+b = 1260 k. *)
  Expand[(-b-a /. b -> 1260 k-a) + 1260 k] === 0 &&
    Expand[(b-a /. b -> 1260 k+a) - 1260 k] === 0,
  Min[Flatten[Table[2-cut-requests,{cut,0,1},{requests,0,1}]]] >= 0,
  Expand[(n-1)+(m-1)+2-(n+m)] === 0,
  (* Each positive order gives a lower bound. Minimise over all of them. *)
  Min[Ceiling[43252003274489856000/Range[1260]]] == 34326986725785600,
  (* Every possible difference of two repetition indices. *)
  Select[Range[-1259,1259],Mod[#,1260]==0&] === {0}};
