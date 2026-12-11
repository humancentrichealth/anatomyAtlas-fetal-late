# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Measure native staged variants and finite preparation interfaces."""
from pathlib import Path
from math import dist
import json
import author as a
from evidence import CANON,NATIVE,RIGHTS,field_read,paths
import native_pipeline as n

def area(path,p):
    d=n.cut_contours(n.mesh_surface(path),p,True,True)
    return {"fluidAreaMm2":[round(c["areaMm2"],6) for c in d["cavities"]],
            "allRegions":[{"areaMm2":round(c["areaMm2"],6),"perimeterMm":round(1000*sum(
                dist(p,q) for p,q in zip(c["polygonOnPlaneM"],c["polygonOnPlaneM"][1:]+c["polygonOnPlaneM"][:1])),5)}
                for c in d["allContours"]]}

def main():
    stages=json.loads((CANON/"stage-native-proof.json").read_bytes())
    assert stages["pass"],"At least one native stage does not pass topology"
    developmental=[]
    for row in stages["stages"]:
        age,sex=row["gestationalAgeWeeks"],row["gonadalPreparation"]
        folder=NATIVE/f"{age}-{sex}"/"export"
        size,head,*_=a.STAGES[age]
        p=row["parts"]
        name="testis" if sex=="male" else "ovary"
        gonads={side:p[side+"-"+name] for side in ("left","right")}
        assert all(side+"-"+("ovary" if name=="testis" else "testis") not in p for side in gonads)
        knee={k:p[k] for k in p if k.endswith("-center")}
        assert len(knee)=={28:0,34:2,40:4}[age]
        bilateral={}
        for side in ("left","right"):
            h=p[side+"-flexed-leg"]["boundsMm"]
            for region,band in (("distal-femoral-center",[-50,-44]),("proximal-tibial-center",[-60,-54])):
                key=side+"-"+region
                if key not in knee:
                    continue
                t=knee[key]["boundsMm"]
                assert all(l<q<=r<u for l,q,r,u in zip(h[0],t[0],t[1],h[1]))
                bilateral[key]={"limb":p[side+"-flexed-leg"]["source"],"center":knee[key]["source"],"bboxWithinNativeLimb":True}
        developmental.append({"ageWeeks":age,"gonadalPreparation":sex,"gonads":gonads,
          "epiphysealCenters":knee,"sameFrameLimbAttachments":bilateral,
          "corticalSectionAxial":area(folder/"left-cerebrum.10d",(0,1,0,-size*.153)),
          "pontocerebellarTissueTerritories":{side:p[side+"-pontocerebellar-tract"] for side in ("right","left")},
          "lateralVentricularBodies":{side:p[side+"-lateral-ventricle"] for side in ("right","left")},
          "airwayAcinarSection":area(folder/"pulmonary-lobes.10d",(0,1,0,-size*.0004)),
          "posteriorFossaSection":area(folder/"posterior-fossa.10d",(0,1,0,-size*.108))})
    over=CANON/"primary"/"export"/(a.SLUG+".sdfb")
    whole={}
    for case in a.REGIONS:
        f=field_read(n.physical_path(over),case)
        whole[case]={**{k:f[k] for k in ("positiveNodesDiscovered","size","level","exterior","pass")},
                     "landmarks":[{k:v for k,v in point.items() if k!="routeD14"} for point in f["anchors"]]}
    pass_stages=stages["pass"]
    n.write_json(CANON/"developmental-material-and-route-scope.json",{**RIGHTS,"pass":pass_stages,
      "models":developmental,"coarseWhole56":whole,
      "cortex": "Distinct primary and secondary profiles at each stage. GA34/40 add tertiary-scale radial folds as explicit native surface relief. These are sampled anatomical profiles, without enumerating the full adult sulcal atlas.",
      "pons":"Paired positive pontocerebellar territories and matched sheath-shaped interfaces share the same intrinsic frame. The boundary-scale preparation depicts regional developmental anatomy without segmenting microscopic myelin.",
      "pulmonary":"Left and right developing acinar recesses are finite molded luminal outpouches. Increasing smaller wall undulations model emerging early alveolar relief; the native lumen still ends in a finite regional crop.",
      "sex":"Independent whole male and female variants at each age. These preparation positions do not predict a universal gestational descent path.",
      "epiphyses":"Paired selected ossification-center preparations at the ends of anatomically flexed leg regions are illustrative visibility milestones. No individualized diagnosis or simulated mineralization kinetics.",
      "physiology":"Routes are actual geometric tissue/vessel sections resolved by local sign. Unresolved whole raster signatures do not provide independent flow validation.",
      "vascularBowelSeparation":"FO, DA, DV and distal bowel have separate focal native fields. Bowel meconium remains physical negative tissue in bowel residual-space raster. The roster aggregate is semantic and does not create native connections.",
      "shuntRegistration":{"globalLocalScale":.40,"offsetsM":a.SOURCE_OFFSETS,"correspondingStages":[28,34,40],
                          "ga28Factor":a.STAGES[28][0],"ga34Factor":a.STAGES[34][0],"ga40Factor":a.STAGES[40][0]}},overwrite=True)

if __name__=="__main__":
    main()

