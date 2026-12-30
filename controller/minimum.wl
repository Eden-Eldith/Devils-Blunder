(* Independent enumeration over partitions with zero-sum twist assignments. *)
edgeTypes = DeleteDuplicates[Flatten[Table[
  With[{rows = Select[Tuples[{0,1},Length[s]],EvenQ[Total[#]]&]},
    {s,LCM@@(s (1+#))}& /@ rows],
  {s,Select[IntegerPartitions[12],EvenQ[Length[#]]&]}],1]];
eligible = Select[Tuples[{spectrum[8,3,0],edgeTypes}],LCM[First[#],Last[Last[#]]]==1260&];
(* Address 30 is the down sticker of DL, zero based. *)
fixDL = AllTrue[{up,rt,fr,bk},#[[31]]==31&];
minimumResult = {eligible,fixDL,2^(5+1-1),2 (32/4 + (2048-32)/28 + 1)};
