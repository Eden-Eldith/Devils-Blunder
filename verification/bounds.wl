(* Enumerate integer partitions and zero-sum cycle twists directly. *)
spectrum[n_,m_,par_] := Union@@Table[
  With[{choices = Select[Tuples[Range[0,m-1],Length[parts]],Mod[Total[#],m]==0&]},
    Function[row,LCM@@MapThread[Function[{k,j},k m/GCD[m,j]],{parts,row}]] /@ choices],
  {parts,Select[IntegerPartitions[n],Mod[n-Length[#],2]==par&]}];
maxima = Table[Max[Outer[LCM,spectrum[8,3,b],spectrum[12,2,b]]],{b,0,1}];
cubeOrder = 8! 12! 3^7 2^11/2;
boundsResult = {maxima,cubeOrder,cubeOrder/Max[maxima]};
