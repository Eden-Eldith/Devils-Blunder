(* Each address must first belong to the correct h orbit. For every
   surviving pair, intersect the allowed exponents for all addresses. *)
possible = Flatten[Subsets[#,{2}]& /@ bins,1];
allowed[a_,b_] := allowed[a,b] = Flatten[Position[powers[[All,a]],b]];
matches[{i_,v_}] := Module[{exps},
  exps = Intersection@@MapThread[allowed,{sig[[i]],sig[[v]]}];
  {i,v,#}& /@ exps];
candidates = Flatten[matches /@ possible,1];
(* The list for (h^j x_i)^(-1) x_v in execution order. *)
difference[{i_,v_,e_}] := roots[[v,powers[[e,inv[[i]]]]]];
diffs = difference /@ candidates;
member[d_] := GroupElementQ[kGroup,PermutationCycles[d]];
distinctResult = {Length[possible],Length[diffs],
  AllTrue[diffs,#[[fixed]]==fixed&],Count[member /@ diffs,True]};
