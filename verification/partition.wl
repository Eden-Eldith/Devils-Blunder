(* Enumerate cases by first appearance, then restore seed-index order. *)
setsOfIndices = GatherBy[Range[7800],keys[[#]]&];
numbered = Sort[Flatten[MapIndexed[Thread[{#1,First[#2]-1}]&,setsOfIndices],1]];
partitionResult = {numbered[[All,1]] === Range[7800],
  Hash[ByteArray[numbered[[All,2]]],"SHA256","HexString"],
  Hash[ByteArray[h-1],"SHA256","HexString"]};
