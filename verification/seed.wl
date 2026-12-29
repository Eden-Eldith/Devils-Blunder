(* One base-32 digit per legal ordered pair. *)
codes = Lookup[AssociationThread[Characters["0123456789ABCDEFGHIJKLMNOPQRSTUV"] -> Range[0,31]],Characters[packed]];
If[Length[codes]!=7800 || !VectorQ[codes,IntegerQ],Abort[]];
turns[faces_] := Flatten[({#,Ordering[#]}& /@ faces),1];
pairs = Flatten[Table[b[[a]],{a,turns[{up,rt}]},{b,turns[{fr,bk,dn,lt}]}],1];
walk = FoldList[pairs[[#2,#1]]&,id,1+codes];
h = Last[walk]; roots = Most[walk]; inv = Ordering /@ roots;
hi = Ordering[h]; powers = NestList[hi[[#]]&,id,1259];
fixed = Select[id,up[[#]]==# && rt[[#]]==# && Mod[#,9]!=5&];
sig = inv[[All,fixed]];
labels = Min /@ Transpose[powers];
bins = GatherBy[Range[Length[roots]],labels[[sig[[#]]]]&];
seedResult = {2 Length[codes],LCM@@(Length /@ First[PermutationCycles[h]]),
 PermutationCycles[powers[[631]]],Length[fixed], Length[bins], Max[Length /@ bins],
 Total[Binomial[Length[#],2]& /@ bins]};
