(* The least exponent fixing the signature divides every stabilising
   exponent. Test all its multiples dividing 1260, in increasing order. *)
periods = (First@FirstPosition[Rest[#],First[#]]&) /@ Transpose[Append[powers,id]];
steps = (LCM@@periods[[#]]&) /@ sig;
inK[d_] := inK[d] = GroupElementQ[kGroup,PermutationCycles[d]];
conj[i_,j_] := roots[[i,powers[[1+Mod[-j,1260],inv[[i]]]]]];
least[i_] := SelectFirst[steps[[i]] Divisors[1260/steps[[i]]],inK[conj[i,#]]&];
exponents = least /@ Range[7800];
orders = 1260 / exponents;
keys = MapThread[{conj[#1,#2],Quotient[#3,8]}&,{Range[7800],exponents,codes}];
cases = DeleteDuplicatesBy[Range[7800],keys[[#]]&];
stabiliserResult = {Sort[Tally[orders]],Sort[Tally[orders[[cases]]]],
  Total[73483200/orders[[cases]]],Total[73483200/orders]};
