from pathlib import Path
from collections import Counter
import sys
import native_pipeline as n
from crossings import surface_pair_screen
p=Path(sys.argv[1])
v,f,l,h=n.mesh_sections(p)
v=[tuple(a+(b-a)*x/65535 for a,b,x in zip(l,h,r)) for r in v]
result=surface_pair_screen(v,f,10000)
regions=Counter()
for d in result["firstCrossings"]:
    first,second=d["triangleVertices"]
    p2=tuple(round(sum(v[i] for t in (first,second) for v in t)/.030) for i in range(3))
    regions[p2]+=1
print({k:v for k,v in result.items() if k!="firstCrossings"},regions)
for d in result["firstCrossings"][:2]:
    print(d)
