# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Anatomical source authority, developmental staging and native vault validation."""
from pathlib import Path
import json
import os
import subprocess
from author import ASSET,CAVITIES,JOB,PLANES,REGIONS,ROOT,SLUG,s
import native_pipeline as n

NS="https://schema.qualiadb.org/medical-atlas#"
QUALIA="https://schema.qualiadb.org/ontology/qualia#"
FMA="http://purl.org/sig/ont/fma/fma"
UB="http://purl.obolibrary.org/obo/UBERON_"
LABEL="http://www.w3.org/2000/01/rdf-schema#label"
PREV=Path("C:/github/anatomy/working/medical-atlas/production-wave-81/active-release.json")
RIGHTS={"copyright":n.RIGHTS,"license":n.LICENSE,"licenseUrl":n.LICENSE_IRI}
SCOPE=("Synthetic late fetal dissection with independent GA28, GA34 and GA40 male and female variants. "
       "Shows progressive cortical folding, separate lateral ventricular spaces and fourth ventricle–median outlet–cisterna magna continuity, pontocerebellar tract territory, "
       "patent tracheobronchial paths to paired saccular and early alveolar relief, foramen ovale flap passage, ductal arch and hepatic venous bypass, "
       "structurally unrelated sigmoid and rectum with retained meconium, separate testicular and ovarian descent, and distal femoral then proximal tibial ossification centers.")
OPEN=("Depths, developmental amplitude and trajectories are illustrative. Separate lateral ventricular bodies do not show every ventricular channel. "
      "Pontocerebellar constituents indicate territory and relative developmental stage, without resolving myelin sheaths or quantifying MRI signal. "
      "Lung figures show liquid-filled terminal acinar region and emerging recesses and omit native cellular septal microstructure and gas exchange. "
      "Vascular routes are verified within local whole-anatomy registrations. A sampled primary-scale alias is recorded separately. "
      "Finite arch and hepatic windows show named branch connections with synthetic terminal caps. Heart-to-arch continuity outside these local preparations, "
      "physiological flow, placental circulation, portal hepatic microcirculation and postnatal shunt closure are outside scope. "
      "The vascular and digestive roster term groups independently verified components whose morphologies and contents remain separate. "
      "Ovarian positions remain pelvic and illustrative, with no implied adult ovarian fossa. Synthetic epiphyseal visibility and limb posture do not determine gestational age, sex or diagnosis. Clinical use remains held pending qualified review.")
HEAD=n.HEADER+f"""@prefix a: <{NS}> .
@prefix qualia: <{QUALIA}> .
@prefix dc: <http://purl.org/dc/elements/1.1/> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
"""
BASE_AUTH=(*s.REFERENCES,("heart",7088,"Heart","0000948","heart"),("umbilical-vein",70317,"Umbilical vein","0002066","umbilical vein"),
           ("ductus-venosus",71007,"Ductus venosus","0002083","ductus venosus"))
AUTH={name:((FMA+str(fma),fl),(UB+ub,ul)) for name,fma,fl,ub,ul in BASE_AUTH}
AUTH.update({"foramen-ovale":((UB+"0004754","foramen ovale of heart"),),"ductus-arteriosus":((UB+"0005440","ductus arteriosus"),)})
COMPONENTS={"csf":"fourth-ventricle","airway":"trachea","fo":"foramen-ovale","da":"ductus-arteriosus","dv":"ductus-venosus","bowel":"large-intestine"}
STUDIES=(*s.SOURCES,
 ("https://pubmed.ncbi.nlm.nih.gov/11273994/",2001,"Fetal Doppler FO and DA, with gestational variability."),
 ("https://doi.org/10.1152/ajpheart.2000.279.3.H1256",2000,"Ductus venosus and umbilical arterial circulation in longitudinal prenatal Doppler."),
 ("https://pmc.ncbi.nlm.nih.gov/articles/PMC4399810/",2015,"Cerebellar connectivity and tract development. Native territory marks the sampled regional trajectory rather than a microstructural myelin measurement."),
 ("https://pubmed.ncbi.nlm.nih.gov/15164408/",2004,"Primary fetal MRI tissue contrast across pons and cerebellar vermis, with age effects."),
 ("https://karger.com/fdt/article-abstract/21/1/26/138197/Size-and-Location-of-the-Fetal-Human-Ovary",2006,"Dissected fetal ovarian position and continued postnatal descent."),
 ("https://pubs.rsna.org/doi/10.1148/radiology.147.3.6844619",1983,"Primary serial prenatal knee ossification observations, used as an illustrative appearance sequence."))

def query(vault,text):
    return json.loads(n.native(ROOT,["sparql","--vault",vault,"--query",text,"--format","json","--limit",1200]).stdout)["bindings"]

def lexical(value):
    return str(value).split("^^",1)[0].strip('"').strip("<>").removesuffix("@en")

def authority(iri,label):
    vault=n.VAULT_FMA if iri.startswith(FMA) else n.VAULT_UBERON
    rows=query(vault,f"SELECT ?value WHERE {{ <{iri}> <{LABEL}> ?value . }}")
    assert label in {lexical(row["?value"]) for row in rows},(iri,label,rows)
    return {"sourceVault":str(vault),"preferredLabel":label,"nativeAuthorityQuery":rows}

def documents(c):
    before=next(row for row in json.loads(PREV.read_bytes())["jobs"] if row["job"]==JOB)
    graph=[HEAD,
      f'<{ASSET}> a a:LateFetalMaturationSeries ; dc:rights "{n.RIGHTS}" ; dct:rights "{n.RIGHTS}" ; dct:creator "Timothy Charles Holborn" ; dct:license <{n.LICENSE_IRI}> .',
      f'<{before["assetId"]}> dct:isReplacedBy <{ASSET}> .']
    terms={}
    expected=set()
    for role,pairs in AUTH.items():
        for iri,label in pairs:
            terms[iri]=authority(iri,label)
            graph.extend((f'<{iri}> <{LABEL}> {json.dumps(label)} .',f'<{ASSET}#{role}> a:anatomicalReference <{iri}> .'))
            expected.add((ASSET+"#"+role,iri,label))
    for i,iri in enumerate(CAVITIES):
        graph.append(f'<{ASSET}> a:registeredCavity <{iri}> .')
        for region,comp in COMPONENTS.items():
            if REGIONS[region][3]==i:
                graph.append(f'<{iri}> a:registeredPreparation <{ASSET}#{comp}> .')
    for sex,gonad in (("male","testis"),("female","ovary")):
        for age in (28,34,40):
            subject=f"{ASSET}#ga{age}-{sex}"
            graph.append(f'<{ASSET}> a:developmentalPreparation <{subject}> .')
            graph.append(f'<{subject}> a:gestationalAgeWeeks {age} ; a:gonadalPreparation "{sex}" ; a:pairedGonad "<{gonad}>" .')
            if age>=34:
                graph.append(f'<{subject}> a:ossificationCenter <{ASSET}#bilateral-distal-femoral-epiphysis> .')
            if age>=40:
                graph.append(f'<{subject}> a:ossificationCenter <{ASSET}#bilateral-proximal-tibial-epiphysis> .')
    graph.extend((
      f'<{ASSET}#fourth-ventricle> a:communicatesVia <{ASSET}#median-outlet> .',
      f'<{ASSET}#median-outlet> a:registeredConnection <{ASSET}#cisterna-magna> .',
      f'<{ASSET}#left-lateral-ventricle> a:distinctFrom <{ASSET}#cisterna-magna> .',
      f'<{ASSET}#right-lateral-ventricle> a:distinctFrom <{ASSET}#cisterna-magna> .',
      f'<{ASSET}#foramen-ovale> a:routeFrom <{ASSET}#right-atrium> ; a:routeTo <{ASSET}#left-atrium> .',
      f'<{ASSET}#ductus-arteriosus> a:routeFrom <{ASSET}#pulmonary-trunk> ; a:routeTo <{ASSET}#descending-aorta> .',
      f'<{ASSET}#ductus-venosus> a:routeFrom <{ASSET}#umbilical-vein> ; a:registeredConnection <{ASSET}#portal-sinus> ; a:routeTo <{ASSET}#terminal-ivc> .',
      f'<{ASSET}#large-intestine> a:separateFrom <{ASSET}#foramen-ovale>, <{ASSET}#ductus-arteriosus>, <{ASSET}#ductus-venosus> ; a:retains <{ASSET}#meconium> .',
      f'<{ASSET}#trachea> qualia:compartmentOccupancy "liquid-filled-prenatal-respiratory-lumen" .'
    ))
    for name,plane in PLANES.items():
        graph.append(f'<{ASSET}#{name}> a a:ExactReferenceCut ; a:planeABCD "{plane}" .')
    c.mkdir(exist_ok=True)
    n.write_text(c/"element.n3","\n".join(graph)+"\n")
    n.write_text(c/"element.shacl.ttl",HEAD+"""a:DevelopmentShape a sh:NodeShape ; sh:targetClass a:LateFetalMaturationSeries ;
     sh:property a:SixPreparations ; sh:property a:ThreeCavityTargets .
a:SixPreparations a sh:PropertyShape ; sh:path a:developmentalPreparation ; sh:minCount 6 ; sh:maxCount 6 ; sh:nodeKind sh:IRI .
a:ThreeCavityTargets a sh:PropertyShape ; sh:path a:registeredCavity ; sh:minCount 3 ; sh:maxCount 3 ; sh:nodeKind sh:IRI .
""")
    n.write_text(c/"element.shex",n.HEADER+f"PREFIX a: <{NS}>\n<LateFetalMaturationSeries> {{ a:developmentalPreparation IRI {{6}} ; a:registeredCavity IRI {{3}} }}\n")
    n.write_text(c/"spatial-rules.n3",HEAD+"{ ?a a:registeredPreparation ?p . ?p a:registeredConnection ?q . } => { ?a a:hasScopedConnection ?q . } .\n")
    n.write_text(c/"species.md",n.HEADER+f"# Late fetal developmental series\n\n{SCOPE}\n\n{OPEN}\n")
    n.write_text(c/"manifest.q42.yaml",n.HEADER+f"""schema: yaml-ld-q42/v2
asset_id: "{ASSET}"
type: LateFetalMaturationSeries
geometry: {SLUG}.10d
field: {SLUG}.sdfb
clinicalStatus: held-pending-qualified-review
frame: {{units: metre, axes: [left X, cranial Y, anterior Z]}}
strata:
  L0: Whole and regional signed section fields
  L1: Native SKL2 flexed fetal posture and cavity identities
  L2: Finite tissue sheets and prenatal fluid spaces
  L3: Molecular development outside model
  L4: Comparative cortical, acinar and mesoscopic tract development
  L5: Obstetric calendar stage, synthetic GA28 GA34 GA40
  L6: L6QuantumPhysics
  L6QuantumPhysics: Outside reference
rights:
  copyright: "{n.RIGHTS}"
  license: "{n.LICENSE}"
  licenseIri: "{n.LICENSE_IRI}"
""")
    receipts=[]
    for name in ("element",SLUG):
        vault=c/(name+".q42")
        if not vault.exists():
            n.native(c,["compile","--source",c/"element.n3","--out",vault,"--format","n3"],c/(name+".compile.log"))
        rows=query(vault,f"SELECT ?s ?term ?label WHERE {{ ?s a:anatomicalReference ?term . ?term <{LABEL}> ?label . }}".replace("a:anatomicalReference",f"<{NS}anatomicalReference>"))
        linked={(lexical(x["?s"]),lexical(x["?term"]),lexical(x["?label"])) for x in rows}
        assert linked==expected,(linked,expected)
        exact=lambda predicate:query(vault,f"SELECT ?o WHERE {{ <{ASSET}> <{predicate}> ?o . }}")
        cavities=exact(NS+"registeredCavity")
        stages=exact(NS+"developmentalPreparation")
        rights=exact("http://purl.org/dc/elements/1.1/rights")
        assert {lexical(x["?o"]) for x in cavities}==set(CAVITIES) and len(stages)==6
        assert [lexical(x["?o"]) for x in rights]==[n.RIGHTS]
        receipts.append({"vault":n.pin(vault),"nativeExactOntologyEdges":sorted(linked),"nativeCavities":cavities,"nativeStagePreparations":stages,"rights":rights})
    n.write_json(c/"native-vault-readback.json",{**RIGHTS,"pass":True,"authoritativeTerms":terms,"nativeVaults":receipts})
    base=Path("C:/github/anatomy")
    files={k:n.pin(base/v["path"],v["sha256"]) for k,v in before["files"].items()}
    w67=ROOT.parents[1]/"anatomy-wave67/fetal-late-ga28-ga40-r2"
    w65=ROOT.parents[1]/"anatomy-wave65/fetal-mid-late-shunts-r2"
    n.write_json(c/"source-register.json",{**RIGHTS,"admittedStageAndShuntAuthoring":[n.pin(w67/"author.py"),n.pin(w67/"profiles.py"),n.pin(w67/"airway_junction.py"),n.pin(w65/"author.py"),n.pin(w65/"shunts.py")],
        "exactSealedWave81RegionalHistorical":{"id":before["assetId"],"files":files,"scope":before["scope"],"openScope":before["openScope"]},
        "studies":[{"source":u,"year":y,"scope":q} for u,y,q in STUDIES],"pinnedSynth":n.pin(n.SYNTH,n.SYNTH_SHA)})
def validate(c,leaf,rig):
    _,_,lo,hi=n.mesh_sections(leaf)
    values={
        "height_or_length_m":(hi[1]-lo[1],"Derived"),
        "body_mass_kg":("Unmeasured synthetic chart","ModelAssumption"),
        "cortical_bmd_g_cm3":("Epiphyseal visibility is illustrative and density unmeasured","ModelAssumption"),
        "kinematic_solver_regime":("Prescribed late fetal flexion poses","ModelAssumption"),
        "joint_swing_twist_limits":([r["bounds"] for r in rig],"Derived"),
        "musculotendon_actuation_pathways":("Synthetic posture landmarks without force prediction","ModelAssumption"),
        "multiscale_strata_l0_l6":(["L0","L1","L2","L3","L4","L5","L6QuantumPhysics"],"Derived"),
    }
    fields=[{"name":k,"value":v,"claim_basis":b} for k,(v,b) in values.items()]
    n.write_json(c/"parameter-ledger.json",{**RIGHTS,"subjectClass":"HumanAnatomy","fields":fields})
    params={"subject_class":"HumanAnatomy","asset_10d_path":str(leaf),"fields":fields,
          "data_ttl":(c/"element.n3").read_text(encoding="utf-8"),"shapes_ttl":(c/"element.shacl.ttl").read_text(encoding="utf-8")}
    rows=(
       {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":JOB,"version":"1"}}},
       {"jsonrpc":"2.0","method":"notifications/initialized"},
       {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"synth_validate_model","arguments":params}},
    )
    env=dict(os.environ,SYNTH_INPUT_ROOT="C:/github",SYNTH_OUTPUT_ROOT=str(ROOT))
    p=subprocess.run([n.SYNTH,"mcp"],cwd=c,env=env,input="\n".join(map(json.dumps,rows))+"\n",
                     capture_output=True,encoding="utf-8",timeout=180,check=True)
    response=next(x["result"] for line in p.stdout.splitlines() if line.startswith("{") and (x:=json.loads(line)).get("id")==2)
    doc=response.get("structuredContent") or json.loads(response["content"][0]["text"])
    assert doc["status"]=="pass" and doc["shacl_extension_validation"]["conforms"],doc
    return n.write_json(c/"native-model-validation.json",{**RIGHTS,**doc})

if __name__=="__main__":
    documents(ROOT/"canonical")

