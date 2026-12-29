(* Right action. An address stores a cubie position and an outward normal.
   Faces U R F D L B, row-major. Wolfram indices start at 1. *)
id = Range[54];
normal = {{0,1,0},{1,0,0},{0,0,1},{0,-1,0},{-1,0,0},{0,0,-1}};
right = {{1,0,0},{0,0,-1},{1,0,0},{1,0,0},{0,0,1},{-1,0,0}};
board = Flatten[Table[With[{n=normal[[f]],t=right[[f]]},{n + x t + y Cross[n,t], n}],
  {f,6},{y,1,-1,-1},{x,-1,1}],2];
turn[n_] := Module[{rot, step},
  rot[w_] := (n.w) n + Cross[w,n];
  step[z_] := If[z[[1]].n == 1, rot /@ z, z];
  (First@FirstPosition[board,step[#]]&) /@ board];
ops = turn /@ normal;
{up,rt,fr,dn,lt,bk} = ops;
kGroup = PermutationGroup[PermutationCycles /@ {up,rt}];
