(* The orbit of E under G, followed by orbits under the seed. *)
ref = 1 + {1,3,5,7,21,23,28,30,32,34,48,50};
images[m_,sets_] := Sort /@ (m[[#]]& /@ sets);
grow[sets_] := Union[sets,Sequence@@(images[#,sets]& /@ ops)];
states = FixedPoint[grow,{ref}];
codeSet[s_] := Total[2^(s-1)];
index = AssociationThread[(codeSet /@ states) -> Range[Length[states]]];
induced = Lookup[index,codeSet /@ images[h,states]];
cycles = First[PermutationCycles[induced]];
components = Join[cycles,List /@ Complement[Range[Length[states]],Flatten[cycles]]];
layerIndex = Association[Flatten[MapIndexed[Thread[#1 -> First[#2]]&,components]]];
visits = Counts[Lookup[layerIndex,Lookup[index,codeSet /@ (Sort /@ inv[[All,ref]])]]];
layersResult = {AllTrue[{up,rt,dn,lt},Sort[#[[ref]]]==ref&],
  Length[states],Length[components],Sort[Tally[Length /@ components]],
  Length[visits],FreeQ[visits,_Missing],MinMax[Values[visits]]};
