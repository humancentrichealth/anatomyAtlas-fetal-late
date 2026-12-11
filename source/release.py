# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Seal and independently reopen the native late fetal release bundle."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import json
import sys

import native_pipeline as n
from author import ROOT,SLUG,ASSET,CAVITIES,JOB,PRODUCER,PLANES,REGIONS,s
from evidence import CANON,NATIVE,paths
from semantics import SCOPE,OPEN,RIGHTS,validate
DISPATCH=Path("C:/github/anatomy/working/medical-atlas/production-wave-83-dispatch")
sys.path.insert(0,str(DISPATCH))
from target_review import check_targets
from named_planes import named_planes
from release_sections import examine

PRIMARY=CANON/"primary"/"export"/(SLUG+".10d")
EXACT=CANON/"exact"
s.CAVITIES=CAVITIES
JOINTS=[(name,parent,length,(swing,swing,twist,twist)) for name,parent,length,swing,twist in s.rig_records()]
NAMES={"csf":"axial-pons-fourth-ventricle-cistern","airway":"coronal-carina-to-paired-terminal-acini",
       "bowel":"offset-sagittal-distal-colon-retained-meconium","fo":"offset-sagittal-interatrial-flap-and-throat",
       "da":"offset-sagittal-ductal-arch-and-isthmus","dv":"coronal-umbilical-ductal-caval-junction"}

def physical_path(p):
    return n.physical_path(p)

def pin(path,expected=None):
    p=physical_path(path)
    buf=p.read_bytes()
    digest=sha256(buf).hexdigest()
    if expected:
        assert digest==expected,(p,digest,expected)
    return {"path":str(p) if str(p).startswith(chr(92)*2+"?") else p.as_posix(),"sha256":digest,"bytes":len(buf)}

def read(path):
    return json.loads(physical_path(path).read_bytes())

def inventory():
    items={PRIMARY.name:PRIMARY,PRIMARY.with_suffix(".sdfb").name:PRIMARY.with_suffix(".sdfb")}
    for folder in sorted(NATIVE.glob("[234][048]-*")):
        for p in sorted((folder/"export").glob("*.10d")):
            items[f"stages/ga{folder.name}/{p.name}"]=p
        items[f"source/ga{folder.name}.vibe"]=folder/"source.vibe"
    for name in PLANES:
        items["history/unscored-exact-primary/"+name+".json"]=EXACT/"export"/(name+".json")
        items["controls/"+name+".10d"]=CANON/"controls-tissue"/"export"/(name+".10d")
    for name in REGIONS:
        leaf,field,cut=paths(name)
        items["windows/"+leaf.name]=leaf
        items["windows/"+field.name]=field
        items["sections/"+NAMES[name]+".json"]=cut
        items["source/"+name+".vibe"]=leaf.parent.parent/"source.vibe"
        items["evidence/"+name+"-native-proof.json"]=CANON/(name+"-native-proof.json")
    for name in ("element.n3","element.q42",SLUG+".q42","element.shacl.ttl","element.shex",
                 "manifest.q42.yaml","species.md","native-vault-readback.json","spatial-rules.n3",
                 "source-register.json","stage-native-proof.json","developmental-material-and-route-scope.json"):
        items[name]=CANON/name
    for folder in ("primary","controls-tissue","exact"):
        items["source/"+folder+".vibe"]=CANON/folder/"source.vibe"
    for name in ("author.py","native_pipeline.py","crossings.py","semantics.py","profiles.py","native_cap.py","airway_junction.py",
                 "lineage67.py","shunts.py","evidence.py","whole.py","exact.py","release.py","development.py"):
        items["source/"+name]=ROOT/name
    return items
def pack(items):
    bundle=CANON/(SLUG+".hmc")
    if not bundle.exists():
        entries,args=[],[]
        for i,(key,path) in enumerate(items.items()):
            kind={".sdfb":"binary",".py":"text"}.get(path.suffix,path.suffix[1:])
            handle=f"asset-{i:03d}"
            entries.append(f'{{key:"{key}",kind:"{kind}",input:"{handle}"}}')
            args.extend(("--input",handle,kind,physical_path(path)))
        deck=CANON/"canonical-pack.vibe"
        n.write_text(deck,n.HEADER.replace("# ","// ")+"let mut asset={files:[\n"+",\n".join(entries)+"\n]};\n")
        n.native(CANON,["produce","--profile","files","--quality-profile","production16","--source",deck,
                 "--out",bundle,"--export-dir",CANON/"export","--present",CANON/(SLUG+".html"),*args],CANON/"pack.log")
    return bundle

def strict_reopen(bundle,items):
    strict=CANON/"strict"/bundle.name
    strict.parent.mkdir(exist_ok=True)
    if not strict.exists():
        n.native(CANON,["produce","--reopen",bundle,"--out",strict,"--export-dir",strict.parent/"export"],CANON/"strict.log")
    assert n.sha(bundle)==n.sha(strict)
    member=[]
    for key,path in items.items():
        digest=n.sha(path)
        assert n.sha(CANON/"export"/key)==n.sha(strict.parent/"export"/key)==digest,key
        member.append({"memberKey":"outputs/"+key,"sha256":digest})
    return strict,n.write_json(CANON/"strict-members.json",{**RIGHTS,"pass":True,"bundle":pin(bundle),
        "strict":pin(strict),"memberCount":len(member),"members":member})

def read_rig(leaf):
    raw=n.section_bytes(leaf,16)
    cbld=n.section_bytes(leaf,8)
    assert raw[:4]==b"SKL2" and unpack_from("<HHH",raw,4)[::2]==(2,len(JOINTS))
    entries=[]
    for i,(name,parent,length,bounds) in enumerate(JOINTS):
        iri=name if name.startswith("urn:") else ASSET+"#"+name
        start=32+64*i
        ident,observed=unpack_from("<QH",raw,start)
        values=unpack_from("<4f",raw,start+16)
        assert ident==n.q_hash(iri) and observed==(65535 if parent is None else parent)
        assert all(abs(a-b)<1e-6 for a,b in zip(bounds,values))
        if iri in CAVITIES:
            assert iri.encode("utf-8") in cbld
        entries.append({"iri":iri,"parentIndex":observed,"bounds":values,"lengthM":length})
    return entries

def previews(leaf,bundle):
    directory=CANON/"preview-selected"
    if not directory.exists():
        n.native(CANON,["preview","--asset",leaf,"--out",directory,"--hmc",bundle,"--asset-key","outputs/"+leaf.name],
                 CANON/"preview.log",gpu=True)
    return {k:pin(directory/(j+"-view-assumed.png")) for k,j in (
        ("front","front"),("side","side"),("threeQuarter","three-quarter"))}

def verify_native():
    receipt=CANON/"native-verify.json"
    if receipt.exists():
        return pin(receipt)
    result=json.loads(n.native(CANON,["verify-outputs",CANON/"export"],timeout=500).stdout)
    assert result["overall_technical_status"]=="pass",result
    return n.write_json(receipt,{**RIGHTS,**result})


def target_entry(case):
    proof=pin(CANON/(case+"-native-proof.json"))
    r=read(proof["path"])
    assert r["pass"],f"Native route or sections are not qualified for {case}"
    b=r["cap"]
    return {"mode":"enclosed","anatomicalConstituent":case,"member":"outputs/sections/"+NAMES[case]+".json",
          "sourceSha256":b["leaf"]["sha256"],"nativeFieldSha256":b["field"]["sha256"],
          "genuineLumenTriangles":b["trianglesWithAllVerticesInRealLumen"],
          "excludedBoundaryTriangles":b["excludedBoundaryTriangles"],"offTargetComponents":b["offTargetComponents"],
          "boundaryComparison":b,"artifacts":[proof]}

def finish():
    items=inventory()
    assert all(physical_path(p).is_file() for p in items.values()), [p for p in items.values() if not physical_path(p).is_file()]
    bundle=pack(items)
    leaf=CANON/"export"/PRIMARY.name
    rig=read_rig(physical_path(leaf))
    with ThreadPoolExecutor(max_workers=4) as pool:
        go=(lambda:strict_reopen(bundle,items),lambda:previews(physical_path(leaf),physical_path(bundle)),verify_native,
            lambda:pin(CANON/"native-model-validation.json") if (CANON/"native-model-validation.json").exists() else validate(CANON,physical_path(leaf),rig))
        (strict,member),views,tech,mod=[f.result() for f in [pool.submit(fn) for fn in go]]
    targets={CAVITIES[0]:target_entry("csf"),CAVITIES[1]:target_entry("airway"),CAVITIES[2]:target_entry("fo")}
    targets[CAVITIES[2]]["counterparts"]=[target_entry(name) for name in ("da","dv","bowel")]
    planes={name:{"member":"outputs/history/unscored-exact-primary/"+name+".json","planeABCD":plane,
        "sourceSha256":pin(leaf)["sha256"],"activeTissueMember":"outputs/controls/"+name+".10d",
        "reason":"Exact whole-model cardinal field is archived. The visitor tissue-only section preserves the actual plane. Individual native regional controls use independently verified volume labels."}
        for name,plane in PLANES.items()}
    files={"leaf":leaf,"field":leaf.with_suffix(".sdfb"),"bundle":bundle,"elementVault":CANON/"element.q42","structureVault":CANON/(SLUG+".q42")}
    pins={k:pin(p) for k,p in files.items()}
    handoff={**RIGHTS,"schema":"qualia.anatomy.producer-handoff/v1","job":JOB,"assetId":ASSET,"producer":PRODUCER,
         "memberKey":"outputs/"+leaf.name,"scope":SCOPE,"openScope":OPEN,"reopenMatch":True,"primarySha256":pin(leaf)["sha256"],
         "threeViews":views,"strictHmc":pin(strict),"targetReviews":targets,"planeReviews":planes}
    packet=next(r for r in read(DISPATCH/"wave-roster.json")["rows"] if r["job"]==JOB)
    sections=examine(bundle)
    claims={*items.values()}
    claims.update(p for p in CANON.rglob("*") if p.is_file() and p.suffix!=".lock"
                  and "/strict/export/" not in p.as_posix() and "/export/" not in p.as_posix())
    claims.update({*files.values(),*(Path(x["path"]) for x in views.values()),strict})
    artifacts=[pin(p) for p in sorted(claims)]
    digest_lookup={str(Path(x["path"]).resolve()):x["sha256"] for x in artifacts}
    qualified=check_targets(packet,handoff,sections,digest_lookup,350,bundle,files,[handoff])
    cut_review=named_planes(packet,sections,handoff)
    assert all(row["sourceSha256"]==handoff["primarySha256"] for row in cut_review.values())
    passed=n.write_json(CANON/"native-target-and-plane-qualification.json",{
        **RIGHTS,"pass":True,"exactNativeBundle":pin(bundle),"targets":qualified,"prescribedPlanes":cut_review,
        "nativeRigReadback":rig})
    evidence=[member,tech,mod,passed,*(pin(CANON/f) for f in (
        "stage-native-proof.json","native-vault-readback.json","source-register.json","developmental-material-and-route-scope.json",
        *(case+"-native-proof.json" for case in REGIONS)))]
    selection=n.write_json(ROOT/"selection.json",{**RIGHTS,"job":JOB,"assetId":ASSET,"producer":PRODUCER,
         "scope":SCOPE,"openScope":OPEN,"mode":"repaired","packageRoot":ROOT.as_posix(),"files":pins,
         "threeViews":views,"strictHmc":pin(strict),"reviewEvidence":evidence})
    existing={x["path"]:x for x in artifacts}
    existing.update({x["path"]:x for x in (passed,selection)})
    handoff["artifacts"]=list(existing.values())
    for a in handoff["artifacts"]:
        pin(a["path"],a["sha256"])
    ready=n.write_json(ROOT/"producer-handoff.json",handoff)
    print(json.dumps({"selection":selection,"handoff":ready,"bundle":pins["bundle"],"artifactCount":len(handoff["artifacts"])}),flush=True)

if __name__=="__main__":
    finish()


