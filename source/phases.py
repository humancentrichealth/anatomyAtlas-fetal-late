import evidence as e
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
old=e.locations

def check(angle):
    anchors,witness=old("da")
    p=e.NATIVE/f"fields-da-rot{angle}"/"export/da.sdfb"
    req=tuple((k,tuple(1000*v for v in e.a.rotate_da(tuple(x/1000 for x in ps),angle))) for k,ps in anchors)
    neg=tuple((k,tuple(1000*v for v in e.a.rotate_da(tuple(x/1000 for x in ps),angle))) for k,ps in witness)
    def selected(case): return (req,neg) if case=="da" else old(case)
    return p,selected

for angle in map(int,sys.argv[1:]):
    p,e.locations=check(angle)
    if not p.exists():
        print(angle,"pending",flush=True)
        continue
    z=e.field_read(p,"da")
    print(angle,z["pass"],z["exterior"],z["positiveNodesDiscovered"],[(q["identity"],q["distanceMm"],q.get("connected")) for q in z["anchors"]+z["negativeTissue"] if q["distanceMm"]<0 or not q.get("connected",True)],flush=True)
