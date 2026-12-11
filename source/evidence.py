# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Read actual native SDFB connectivity and independent native section geometry."""
from collections import deque
from functools import lru_cache
from itertools import product
from pathlib import Path
from struct import unpack_from
from concurrent.futures import ThreadPoolExecutor
import json
import author as a
import native_pipeline as n
from native_cap import raster
from crossings import surface_pair_screen

RIGHTS={"copyright":n.RIGHTS,"license":n.LICENSE,"licenseUrl":n.LICENSE_IRI}
ROOT=a.ROOT
CANON=ROOT/"canonical"
NATIVE=ROOT/"native-f"
SRC={
 "fo":(("right-atrium",(-10,7.9,1.1)),("septal-flap-tunnel",(0,5.1,2.4)),("left-atrium",(11,7.8,-.1))),
 "da":(("pulmonary-trunk",(27,17,12.7)),("pulmonary-side",(27,22,12.8)),("ductal-origin",(23.8,28,12.4)),("ductal-bend",(25.6,33,9.8)),("superior-duct",(26.5,37,4.6)),("duct-midline",(27,38,-2.2)),("aortic-side",(27,35.3,-8.7)),("descending-junction",(27,31,-12.8)),("descending-aorta",(31,23,-16.2)),("descending-distal",(31.3,19,-17)),("left-pulmonary-branch",(34.9,28.8,12.5)),("aortic-arch-side",(19.7,23.3,-15.2))),
 "dv":(("umbilical-inflow",(11,-55,-9.7)),("umbilical-to-portal",(11,-49.2,-12.9)),("portal-sinus",(11,-45.7,-15.6)),("ductal-origin",(11,-42.4,-17.8)),("ductal-mid",(11,-38.8,-19.5)),("caval-confluence",(11,-35.4,-22)),("terminal-ivc",(11,-32.8,-22.6)),("portal-side-branch",(6.8,-42.4,-15))),
}
D14=tuple(tuple(sign*v for v in d) for d in product((0,1),repeat=3) if any(d) for sign in [-1,1])

def locations(case,registered=False):
    if case not in SRC:
        return a.s.FIELD_LANDMARKS[("csf","airway","bowel").index(case)]
    organ=a.REGIONS[case][0]
    offset=a.SOURCE_OFFSETS[organ]
    def transform(p):
        physical=tuple(.00040*x+y for x,y in zip(p,offset))
        local=a.rotate_da(physical,13) if registered and case=="da" else physical
        return tuple(1000*x for x in local)
    walls={"fo":(("anterior-septal-rim",(0,14,5)),),
           "da":(("aortic-outer-wall",(27.5,40,7.5)),),
           "dv":(("hepatic-parenchyma",(15,-43,-16)),)}[case]
    return tuple((k,transform(p)) for k,p in SRC[case]),tuple((k,transform(p)) for k,p in walls)

def paths(case):
    p=NATIVE/("fields-"+case+("-rot13" if case=="da" else ""))/"export"
    return p/(case+".10d"),p/(case+".sdfb"),p/case/"control.json"

def field_read(field,case,registered=False):
    size,spacing,level,remote,cell=n.decode_field(field)
    raw=lru_cache(maxsize=None)(remote)
    origin=unpack_from("<3f",field.read_bytes(),12)
    primary,walls=locations(case,registered)
    anchors=[{"identity":label,"physicalMm":point,"cell":cell(point),"distanceMm":1000*raw(cell(point))}
             for label,point in primary]
    witnesses=[{"identity":label,"physicalMm":point,"cell":cell(point),"distanceMm":1000*raw(cell(point))}
               for label,point in walls]
    seed=anchors[0]["cell"]
    queue=deque([seed]) if raw(seed)>0 else deque()
    previous={seed:None} if queue else {}
    edge=None
    required={x["cell"] for x in anchors}
    while queue:
        p=queue.popleft()
        if any(i in (0,b-1) for i,b in zip(p,size)):
            edge=p
            if required<=previous.keys():
                break
        for d in D14:
            t=tuple(x+y for x,y in zip(p,d))
            if t not in previous and all(0<=i<b for i,b in zip(t,size)) and raw(t)>0:
                previous[t]=p
                queue.append(t)
    for q in anchors:
        q["connected"]=q["cell"] in previous
        p=q["cell"] if q["connected"] else None
        route=[]
        while p is not None:
            route.append({"pointMm":[1000*(o+d*i) for o,d,i in zip(origin,spacing,p)],"cell":p,"distanceMm":1000*raw(p)})
            p=previous[p]
        q["routeD14"]=list(reversed(route))
    escape=[]
    p=edge
    while p is not None:
        escape.append({"pointMm":[1000*(o+d*i) for o,d,i in zip(origin,spacing,p)],"cell":p,"distanceMm":1000*raw(p)})
        p=previous[p]
    return {"escapePath":escape[::-1],"field":n.pin(field),"size":size,"level":level,"positiveNodesDiscovered":len(previous),
            "entrance":seed,"exterior":edge,"anchors":anchors,"negativeTissue":witnesses,
            "pass":edge is None and all(q["connected"] for q in anchors) and all(q["distanceMm"]<0 for q in witnesses)}

def stage(age,sex):
    folder=NATIVE/f"{age}-{sex}"/"export"
    path=folder/"complete-stage.10d"
    indices,triangles,lo,hi=n.mesh_sections(path)
    points=[tuple(a+(b-a)*x/65535 for a,b,x in zip(lo,hi,r)) for r in indices]
    t=n.topology_probe(path)
    crosses=surface_pair_screen(points,triangles,4)
    tissue={}
    for p in sorted(folder.glob("*.10d")):
        _,_,l,h=n.mesh_sections(p)
        tissue[p.stem]={"source":n.pin(p),"boundsMm":[[1000*v for v in r] for r in [l,h]],"bboxMidpointMm":[500*(x+y) for x,y in zip(l,h)]}
    ok=not crosses["crossingPairs"] and not t["degenerateTriangles"] and all(not(c["openEdges"] or c["nonmanifoldEdges"] or c["windingDefects"]) for c in t["components"])
    result={**RIGHTS,"gestationalAgeWeeks":age,"gonadalPreparation":sex,
       "full":n.pin(path),"source":n.pin(folder.parent/"source.vibe"),"parts":tissue,
       "topology":t,"crossingScreen":crosses,"pass":ok}
    print(age,sex,ok,crosses["crossingPairs"],flush=True)
    return result

def examine(case):
    leaf,field,cut=paths(case)
    c=a.REGIONS[case][3]
    d=raster(leaf,field,cut)
    f=field_read(field,case,registered=True)
    exact_primary=NATIVE/"40-male"/"export"/(a.REGIONS[case][0].replace("_","-")+".10d")
    plane=d["planeABCD"]
    r=n.cut_contours(n.mesh_surface(exact_primary),plane,True,True)
    g=n.cut_contours(n.mesh_surface(leaf),plane,True,True)
    from math import dist
    polys=lambda result:[c["polygonOnPlaneM"] for c in result["allContours"]]
    u,v=polys(r),polys(g)
    if case=="da":
        u=[[a.rotate_da((0,y,z),13)[1:] for y,z in ring] for ring in u]
    def segment_distance(p,q,r):
        delta=tuple(b-a for a,b in zip(q,r))
        t=max(0,min(1,sum((a-b)*d for a,b,d in zip(p,q,delta))/sum(d*d for d in delta))) if q!=r else 0
        return dist(p,tuple(a+t*d for a,d in zip(q,delta)))
    def directed(first,second):
        segments=[(p,q) for ring in second for p,q in zip(ring,ring[1:]+ring[:1])]
        return max(min(segment_distance(p,q,r) for q,r in segments) for ring in first for p in ring)
    mapped=[directed(u,v),directed(v,u)]
    ok=not d["offTargetComponents"] and d["trianglesWithAllVerticesInRealLumen"]>=350 and d["wallTriangles"]>=200
    result={**RIGHTS,"region":case,"targetIri":a.CAVITIES[c],"cap":d,"signed":f,
            "sameFrameSource":{"part":n.pin(exact_primary),"forward":"Rotate +13 degrees about X through (0,0.017,0.035) SI metres" if case=="da" else "identity SI metres","inverse":"Rotate -13 degrees about the same X axis" if case=="da" else "identity SI metres",
                               "contourNearestMaxM":mapped,"exactContourAreasMm2":[x["areaMm2"] for x in r["cavities"]],"registrationToleranceM":.000065,"justification":"Compare exact mesh contour segments. The tolerance is smaller than a third of the relevant effective local field cell and accounts for CSG deterministic tessellation variation under rigid coordinate phase."},
            "pass":ok and f["pass"] and max(mapped)<.000065}
    print(case,result["pass"],d["trianglesWithAllVerticesInRealLumen"],d["wallTriangles"],f["exterior"],[(v["identity"],round(v["distanceMm"],4),v.get("connected")) for v in (*f["anchors"],*f["negativeTissue"])],mapped,flush=True)
    n.write_json(CANON/(case+"-native-proof.json"),result,overwrite=True)
    return result

if __name__=="__main__":
    from sys import argv
    if argv[1]=="stages":
        with ThreadPoolExecutor(3) as ex:
            stages=list(ex.map(lambda row:stage(*row),product((28,34,40),("male","female"))))
        n.write_json(CANON/"stage-native-proof.json",{**RIGHTS,"pass":all(stage["pass"] for stage in stages),"stages":stages},overwrite=True)
    else:
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(examine,argv[1:] if len(argv)>1 and argv[1]!="fields" else a.REGIONS))





