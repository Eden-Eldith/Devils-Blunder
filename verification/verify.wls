(* Run in a fresh kernel with wolframscript -file verification/verify.wls *)
folder = DirectoryName[ExpandFileName[$InputFileName]];
read[name_] := Get[FileNameJoin[{folder,name<>".wl"}]];
check[name_,actual_,expected_] := If[SameQ[actual,expected],
  Print[name,"  ",InputForm[actual]],Print["FAIL ",name,"  ",InputForm[actual]];Exit[1]];
tokens = StringSplit[Import[FileNameJoin[{DirectoryName[folder],"certificate.txt"}],"Text"]];
check["turns",Length[tokens],15600];
signs[faces_] := Flatten[({#,#<>"'"}& /@ Characters[faces]),1];
dictionary = Tuples[{signs["UR"],signs["FBDL"]}];
key = AssociationThread[(StringRiffle /@ dictionary) -> Characters["0123456789ABCDEFGHIJKLMNOPQRSTUV"]];
letters = Lookup[key,StringRiffle /@ Partition[tokens,2]];
check["legal pairs",AllTrue[letters,StringQ],True];
packed = StringJoin[letters];
read["geometry"]; read["groups"]; read["bounds"]; read["substitution"];
check["groups",groupsResult,{43252003274489856000,21119142223872000,73483200,
  ConstantArray[36741600,8],36741600,ConstantArray[20,6],True}];
check["orders and bound",boundsResult,{{1260,840},43252003274489856000,34326986725785600}];
check["identities",symbolicResult,ConstantArray[True,10]];
read["seed"];
check["seed",seedResult,{15600,1260,Cycles[{{4,38},{35,53}}],16,5240,10,3916}];
read["distinct"];
check["distinct tiles",distinctResult,{3916,38,True,0}];
check["membership",member /@ diffs,ConstantArray[False,38]];
read["layers"];
check["layers",layersResult,{True,2048,80,{{4,8},{28,72}},80,True,{7,157}}];
read["stabilisers"];
check["stabilisers",stabiliserResult,{{{1,4902},{3,2754},{5,144}},{{1,4},{3,80},{5,142}},
  4340407680,429788540160}];
read["partition"];
check["case map and product",partitionResult,{True,
  "185dd4fba721cb696844243e0bf20c6504ef5f414a82fb2aca742ec6d47ff201",
  "6a6d1d7f6110f284b6e08412892a26cbe02b3c92efb54f0a93632642a7968930"}];
Print["All Wolfram checks passed."];
