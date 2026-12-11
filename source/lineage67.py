# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Wave 67 late fetal maturation, based on the Wave 62 fetal viscera production path."""
from profiles import dimensions, STAGES
from airway_junction import branches
from crossings import surface_pair_screen
from datetime import datetime,timezone
from hashlib import sha256
from math import cos,pi,sin,sqrt,exp
from pathlib import Path
from shutil import copyfile
from struct import unpack_from
from time import sleep
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict, deque, Counter
from itertools import product
import json,os,subprocess,re,sys

HERE = Path(__file__).resolve().parent
SYNTH = Path(r"C:\github\synth\target-prod\debug\synth.exe")
SYNTH_SHA = "8f482ddbda9bf10644d927b88e6f6a25159f6f4ace2f8bcd087a06382a177e04"
JOB = "FETAL-LATE"
PRODUCER = "w67-p3-fetal-late-ga28-ga40"
NS = "https://schema.qualiadb.org/medical-atlas#"
ASSET_IRI = "urn:qualia:anatomy:medical-atlas:development:fetal:human-fetal-ga28-to-ga40-near-term-craniosomatic-visceral-and-brainstem-alveolar-maturation-skl2:r2"
SLUG = ASSET_IRI.split(":")[-2]
RUN = os.environ.get("FETAL_CANDIDATE", "canonical")
WALL = ASSET_IRI + "#registered-late-fetal-tissue"
RIGHTS = "Copyright (c) 2026 Timothy Charles Holborn"
LICENSE = "CC BY-NC-ND 4.0"
LICENSE_IRI = "https://creativecommons.org/licenses/by-nc-nd/4.0/"
HEADER = f"# {RIGHTS}\n# {LICENSE} {LICENSE_IRI}\n"
VAULT_FMA = Path(r"C:\github\ontology\biomedical\FMA\fma.q42")
VAULT_UBERON = Path(r"C:\github\ontology\biomedical\uberon\uberon.q42")
NAMED_CAVITY_FRAGMENTS = (
    "#late-fetal-fourth-ventricle-cisternal-lumen",
    "#late-fetal-tracheobronchial-saccular-lumen",
    "#late-fetal-gastrointestinal-meconium-lumen",
)
CAVITIES = [ASSET_IRI+part for part in NAMED_CAVITY_FRAGMENTS]
PLANES = (
    ("midsagittal-fetal-brainstem-thorax", (1,0,0,0), 0, "Exact registered midline hindbrain and thorax control"),
    ("coronal-saccular-lungs", (0,0,1,-.006), 1, "Exact registered coronal carina and paired terminal pouches"),
    ("axial-fetal-cranium-pons", (0,1,0,-.108), 0, "Exact registered transverse pontocerebellar level"),
    ("sagittal-distal-colon-meconium", (1,0,0,-.003), 2, "Registered distal sigmoid and rectal companion with the retained meconium occupant"),
)
REFERENCES = (
    ("fourth-ventricle",78469,"Fourth ventricle","0002422","fourth ventricle"),
    ("trachea",7394,"Trachea","0003126","trachea"),
    ("large-intestine",7201,"Large intestine","0000059","large intestine"),
)
SOURCES = (
    ("https://pmc.ncbi.nlm.nih.gov/articles/PMC3689448/",2013,"Prenatal MRI maturation score from 25 to 35 obstetric weeks. Early occipital sulcation and later secondary sulci inform stage-dependent cortical relief."),
    ("https://pmc.ncbi.nlm.nih.gov/articles/PMC7975558/",2000,"Prenatal MRI series of primary and secondary sulcation, observed during 22 to 38 gestational weeks."),
    ("https://thorax.bmj.com/content/29/1/90",1974,"Human fetal bronchopulmonary postmortem observations of increasing saccular complexity toward birth."),
    ("https://pubmed.ncbi.nlm.nih.gov/6538770/",1984,"Human late-gestation lung morphometry. The age of early alveolar development varies across specimens."),
    ("https://pubmed.ncbi.nlm.nih.gov/41843073/",2026,"Fetal MRI brainstem and cerebellar substructure volumes, which directly inform the earlier portion of the modeled age range."),
    ("https://pubmed.ncbi.nlm.nih.gov/9618845/",1998,"Prenatal sonographic observations of testicular descent with variation by gestational age."),
    ("https://journals.sagepub.com/doi/10.1177/2058460118761206",2018,"Fetal MRI measurements of colon and rectal growth across gestation."),
    ("https://pubmed.ncbi.nlm.nih.gov/15908548/",2005,"Fetal MRI appearance and distribution of meconium across gestational ages."),
)
OVERLAY_INPUTS = (
    ("source.vibe","vibe","authoring/source.vibe"), ("element.n3","n3","semantics/element.n3"),
    ("element.q42","q42","semantics/element.q42"), (f"{SLUG}.q42","q42",f"semantics/{SLUG}.q42"),
    ("element.shacl.ttl","ttl","semantics/element.shacl.ttl"), ("element.shex","shex","semantics/element.shex"),
    ("partonomy-rules.n3","n3","semantics/partonomy-rules.n3"), ("rights/authorship.n3","n3","rights/authorship.n3"),
    ("manifest.q42.yaml","yaml","manifest.q42.yaml"), ("species.md","md","species.md"),
)
def heartbeat():
    folder = HERE / RUN
    folder.mkdir(parents=True,exist_ok=True)
    (folder/"heartbeat.txt").write_text(HEADER+datetime.now(timezone.utc).isoformat()+"\n",encoding="utf-8")

def package_dir():
    return HERE/RUN

def assemble_vibe(name, keys):
    parts = ",".join(f'{{key: "{key}", mesh: {key}}}' for key in keys)
    return f'let {name} = capability.invoke("hypermedia.manifold.sweep_assembly_profile", {{title: "{name}", parts: [{parts}]}});'

def weld(name, source):
    return f'let {name} = capability.invoke("hypermedia.manifold.realize_instances", {{instances: {{prototype: {source}.mesh, points: [[0,0,0]]}}}});'


def branched_vibe(name, rings, forks,flip=False):
    pieces=[]
    identifiers=[]
    for i,(patch,count) in enumerate(branches(rings,forks)):
        if flip:
            patch=[ring[::-1] for ring in patch]
        part=f"{name}_patch_{i}"
        pieces.append(loft_invoke(part,vibe_sections(patch),caps=False,samples=count))
        if count==1:
            clean=part+"_clean"
            pieces.append(f'let {clean} = capability.invoke("hypermedia.manifold.realize_instances", {{instances: {{prototype: {part}, points: [[0,0,0]]}}}});')
            part=clean
        identifiers.append(part)
    return pieces+[assemble_vibe(name+"_patches",identifiers),weld(name,name+"_patches")]


def concave_shell_vibe(rings):
    """Build dissection rim panels from convex quads on either end plane."""
    rows=[loft_invoke("dorsal_skin",vibe_sections(rings),"linear",caps=False)]
    shell_parts=["dorsal_skin"]
    width=len(rings[0])//2
    for cap,ring in enumerate((rings[0],rings[-1])):
        for j in range(width-1):
            panel=[ring[k] for k in (j,j+1,len(ring)-j-2,len(ring)-j-1)]
            if cap == 0:
                panel=panel[::-1]
            pole=[tuple(sum(p[i] for p in panel)/4 for i in range(3))]*4
            patch=f"dorsal_rim_{cap}_{j}"
            rows.append(loft_invoke(patch,vibe_sections([panel,pole]),"linear",caps=False,samples=1))
            cleaned=patch+"_clean"
            rows.append(f'let {cleaned} = capability.invoke("hypermedia.manifold.realize_instances", {{instances: {{prototype: {patch}, points: [[0,0,0]]}}}});')
            shell_parts.append(cleaned)
    return rows+[assemble_vibe("dorsal_skin_patches",shell_parts),weld("dorsal_envelope","dorsal_skin_patches")]


def sculpt_vibe(stage=40):
    rows = [HEADER.replace("# ","// "), 'requires [capability("capability.invoke")];']
    records,lung,airway=dimensions(stage)
    rows.extend(concave_shell_vibe(records["dorsal_envelope"]))
    for name,rings in records.items():
        if name!="dorsal_envelope":
            rows.append(loft_invoke(name,vibe_sections(rings),"linear"))
    rows.extend(branched_vibe("pulmonary_mantle",*lung,flip=True))
    rows.extend(branched_vibe("airway_cutter",*airway))
    for family in ("cisternal","intestinal"):
        inverted=[ring[::-1] for ring in records[family+"_cutter"]]
        rows.append(loft_invoke(family+"_interior",vibe_sections(inverted),"linear"))
    for name,wall,inner in (
        ("posterior_fossa","posterior_fossa_solid","cisternal_interior"),
        ("pulmonary_lobes","pulmonary_mantle","airway_cutter"),
        ("distal_colon","colon_solid","intestinal_interior"),
    ):
        rows.extend((assemble_vibe(name+"_paired",(wall,inner)),weld(name,name+"_paired")))
    rows.extend((
        assemble_vibe("colon_and_contents",("distal_colon","meconium")),
        weld("gastrointestinal","colon_and_contents"),
        assemble_vibe("cranial_assembly",("left_cerebrum","right_cerebrum","posterior_fossa")),
        weld("cranial","cranial_assembly"),
        assemble_vibe("body_assembly",("dorsal_envelope","cranial","pulmonary_lobes",
            "gastrointestinal","left_testis","right_testis","left_flexed_arm",
            "right_flexed_arm","left_flexed_leg","right_flexed_leg")),
        weld("wall_mesh","body_assembly"),
    ))
    return "\n".join(rows)+"\n"


def seal_invoke(name,lumen_iri,surface,resolution,padding=.004):
    return f"""let {name} = capability.invoke("hypermedia.manifold.seal_sdf_brick_10d", {{
      mesh: {surface}, entity_iri: "{ASSET_IRI}", wall_iri: "{WALL}", lumen_iri: "{lumen_iri}",
      resolution: {resolution}, padding: {padding}, narrow_band_voxels: 4.0
}});"""


def compile_mesh(variable, mesh, entity):
    return f'let {variable} = capability.invoke("hypermedia.manifold.compile_10d", {{mesh: {mesh}, entity_iri: "{ASSET_IRI}#{entity}"}});'


def file_bank(rows, entries):
    return "\n".join(rows) + "\nlet mut asset = {files: [\n" + ",\n".join(
        f'{{key: "{key}", resource: {handle}}}' for key,handle in entries.items()
    ) + "\n]};\n"

def preflight(vibe):
    forbidden = r'seal_leaf_assembly_10d|compile_vertebrate_anatomy_10d|import_mesh|fovea_cutter|op\s*:\s*"union"|scale\s*:\s*\[\s*-1'
    if re.search(forbidden,vibe) or re.search(r'anatomy-wave67-[^/"]*\.q42',vibe):
        raise ValueError("Generated Vibe failed native operation and locality preflight")

GEOMETRY_LEAVES = (
     ("anatomy","wall_mesh"),("external-craniosomatic-contour","external_craniosomatic_contour"),
     ("cranial","cranial"),("posterior-fossa","posterior_fossa"),("cisternal-cast","cisternal_cutter"),
     ("lung","pulmonary_lobes"),("airway-cast","airway_cutter"),("colon","gastrointestinal"),
     ("meconium","meconium"),("gut-cast","intestinal_cutter"),("left-testis","left_testis"),
)


def cut_vibe(name,source,plane):
    return f"""let {name} = capability.invoke("hypermedia.manifold.configure_interactive_cutaway", {{
    source: {source}, plane_abcd: [{','.join(map(fmt,plane))}]
}});"""


def rig_records():
    landmarks=(
        ("fetal-pelvic-root",None,.066,0,0),
        ("flexed-thoracic-axis",0,.114,.24,.12),
        ("flexed-craniocervical-axis",1,.047,.31,.14),
        ("left-flexed-hip",0,.057,1.13,.32),("right-flexed-hip",0,.057,1.13,-.32),
        ("left-flexed-knee",3,.049,1.39,0),("right-flexed-knee",4,.049,1.39,0),
        ("left-flexed-elbow",1,.041,1.08,.20),("right-flexed-elbow",1,.041,1.08,-.20),
    )
    cavity_parent=(2,1,0)
    return (*landmarks,*[(c,cavity_parent[i],.012,0,0) for i,c in enumerate(CAVITIES)])


def rig_vibe():
    joints=[]
    for key,parent,length,swing,twist in rig_records():
        iri=key if key.startswith("urn:") else ASSET_IRI+"#"+key
        anchor=f"parent: {parent}," if parent is not None else ""
        joints.append(f'''{{iri: "{iri}", {anchor} swing_twist_rad: [{swing},{swing},{twist},{twist}],
          solver_regime: 0, cortical_bmd_mg_cm3: 0, trabecular_bv_tv: 0, bone_length_m: {length},
          segment_mass_kg: 0.001, epistemic_tier: 6, observation_method: 0, confidence_q8: 170,
          flags: 0, provenance_assertion_idx: 0}}''')
    return 'let rigged = capability.invoke("hypermedia.kinetics.compile_skl2_rig", {source: sealed.asset, joints: ['+ ",".join(joints) + ']});'


def overlay_vibe(index=None, stage=40):
    rows=[sculpt_vibe(stage)]
    entries={}
    if index is None:
        for out,mesh in GEOMETRY_LEAVES:
            name="leaf_"+out.replace("-","_")
            rows.append(compile_mesh(name,mesh,f"ga{stage}-{out}"))
            entries[f"{out}.10d"]=name
    if index == 0:
        rows.append(seal_invoke("sealed",CAVITIES[0],"wall_mesh",56))
        rows.append(rig_vibe())
        entries.update({f"{SLUG}.10d":"rigged.container_10d",f"{SLUG}.sdfb":"sealed.field","controls/full-source.10d":"sealed.asset"})
        for i,(key,plane,_,_) in enumerate(PLANES[:3]):
            rows.append(cut_vibe(f"control_{i}","sealed.asset",plane))
            entries[f"controls/{key}.json"]=f"control_{i}.descriptor"
    if index is not None and index > 0:
        cavity=index-1
        source=("posterior_fossa","pulmonary_lobes","gastrointestinal")[cavity]
        slug=NAMED_CAVITY_FRAGMENTS[cavity][1:]
        rows.append(seal_invoke("sealed",CAVITIES[cavity],source,48))
        entries.update({f"{slug}.10d":"sealed.asset",f"{slug}.sdfb":"sealed.field"})
        for i,(key,plane,which,_) in enumerate(PLANES):
            if which==cavity:
                rows.append(cut_vibe(f"cut_{i}","sealed.asset",plane))
                entries[f"sections/{key}.json"]=f"cut_{i}.descriptor"
    return file_bank(rows,entries),entries


def run_native_source(folder,vibe):
    write_text(folder/"source.vibe",vibe)
    preflight((folder/"source.vibe").read_text(encoding="utf-8"))
    hmc = folder/"source-leaf.hmc"
    if not hmc.exists():
        native(folder,["produce","--profile","files","--quality-profile","production16",
            "--source",folder/"source.vibe","--out",hmc,"--export-dir",folder/"export"],
            folder/"produce.log")
    return folder/"export"

def probe():
    stage=int(os.environ.get("FETAL_STAGE","40"))
    folder=package_dir()/f"ga{stage}-geometry"
    export=run_native_source(folder,overlay_vibe(stage=stage)[0])
    for key in ("anatomy","cranial","lung","colon","external-craniosomatic-contour"):
        leaf=export/f"{key}.10d"
        if not (folder/f"{key}-preview").exists():
            native(folder,["preview","--asset",leaf,"--out",folder/f"{key}-preview"],folder/f"{key}-preview.log")


def sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()

def pin(path, expected=None):
    actual = sha(path)
    if expected and actual != expected:
        raise SystemExit(f"digest mismatch {path}\n expected {expected}\n actual   {actual}")
    return {"path": Path(path).as_posix(), "sha256": actual, "bytes": Path(path).stat().st_size}

def write_text(path, text, overwrite=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        prior = path.read_text(encoding="utf-8")
        if prior != text and not overwrite:
            raise SystemExit(f"refusing to overwrite differing {path}")
        if prior == text:
            return pin(path)
    path.write_text(text, encoding="utf-8", newline="\n")
    return pin(path)

def write_json(path, doc, overwrite=False):
    return write_text(path, json.dumps(doc, indent=2, ensure_ascii=False) + "\n", overwrite=overwrite)

def fmt(value):
    text = f"{value:.9f}".rstrip("0").rstrip(".")
    if text == "-0":
        return "0"
    return text

def vibe_sections(rings):
    rows = []
    for ring_pts in rings:
        body = ",".join("[" + ",".join(fmt(axis) for axis in point) + "]" for point in ring_pts)
        rows.append("[" + body + "]")
    return ",\n".join(rows)

def loft_invoke(name, sections, interpolation="cubic",caps=True,samples=2):
    return f"""let {name} = capability.invoke("hypermedia.manifold.loft", {{
    sections: [
{sections}
    ],
    interpolation: "{interpolation}",
    samples: {samples},
    caps: {str(caps).lower()}
}});"""

def difference_invoke(name, a, b):
    return f"""let {name} = capability.invoke("hypermedia.manifold.boolean_3d", {{
    a: {a}, b: {b}, op: "difference"
}});"""

def identity_from_10d(path):
    data = Path(path).read_bytes()
    if data[:6] != b"10d\0\2\0":
        raise SystemExit(f"not a v2 10d: {path}")
    table, count = unpack_from("<II", data, 56)
    sections = {}
    for j in range(count):
        row = table + 24 * j
        kind = data[row]
        offset, size = unpack_from("<II", data, row + 4)
        sections[kind] = data[offset : offset + size]
    mid = sections.get(15, b"")
    fields = {}
    for j in range(112, len(mid), 48):
        kind = unpack_from("<H", mid, j + 8)[0]
        section = unpack_from("<I", mid, j + 20)[0]
        offset, size = unpack_from("<QQ", mid, j + 28)
        fields.setdefault(kind, []).append(sections.get(section, b"")[offset : offset + size])
    holo = fields.get(0x306, [b""])[0]
    sdfb = fields.get(0x307, [b""])[0]
    cbld = fields.get(0x305, [b""])[0]
    mesh = sections.get(1, b"")
    mesh_vertices = unpack_from("<I", mesh, 4)[0] if len(mesh) >= 12 else 0
    mesh_triangles = unpack_from("<I", mesh, 8)[0] if len(mesh) >= 12 else 0
    blob = data
    return {
        "sha256": sha256(data).hexdigest(),
        "archetype_entity_id": mid[16:32].hex() if len(mid) >= 32 else None,
        "bytes": len(data),
        "typed": {f"0x{kind:03x}": len(payloads) for kind, payloads in sorted(fields.items())},
        "section_types": {f"0x{kind:02x}": len(payload) for kind, payload in sorted(sections.items())},
        "has_sdfb": 0x307 in fields or 24 in sections,
        "has_holo": 0x306 in fields and holo[:4] == b"HOLO",
        "has_cbld": 0x305 in fields,
        "has_aref": 0x301 in fields,
        "has_iovr": 0x302 in fields,
        "has_inst": 0x303 in fields,
        "has_skl2": 0x10 in sections,
        "holo_magic": holo[:4].decode("ascii", errors="replace") if holo else None,
        "sdfb_magic": sdfb[:4].decode("ascii", errors="replace") if sdfb else (
            sections.get(24, b"")[:4].decode("ascii", errors="replace") if 24 in sections else None
        ),
        "cbld_magic": cbld[:4].decode("ascii", errors="replace") if cbld else None,
        "inline_mesh": 1 in sections,
        "mesh_vertex_count": mesh_vertices,
        "mesh_triangle_count": mesh_triangles,
    }

def gpu_busy(text):
    lowered = (text or "").lower()
    return any(
        token in lowered
        for token in (
            "gpu busy",
            "gpu is busy",
            "device busy",
            "resource busy",
            "slot busy",
            "in use by another",
            "vk_error_device_lost",
            "vk_not_ready",
            "failed to create device",
            "queue is busy",
        )
    )

def native(cwd, args, log=None, timeout=3600, check=True, gpu=False):
    heartbeat()
    if sha(SYNTH) != SYNTH_SHA:
        raise SystemExit("synth.exe digest is not 0.0.41.21")
    env = os.environ.copy()
    env["SYNTH_INPUT_ROOT"] = r"C:\github"
    env["SYNTH_OUTPUT_ROOT"] = str(HERE)
    command = [str(SYNTH), *map(str, args)]
    delays = (0, 120, 180) if gpu else (0,)
    last = None
    for attempt, delay in enumerate(delays):
        heartbeat()
        if delay:
            sleep(delay)
        if log is None:
            result = subprocess.run(
                command, cwd=cwd, env=env, timeout=timeout, capture_output=True, encoding="utf-8"
            )
            text = (result.stdout or "") + "\n" + (result.stderr or "")
        else:
            log.parent.mkdir(parents=True, exist_ok=True)
            mode = "wb" if attempt == 0 else "ab"
            with log.open(mode) as handle:
                if attempt:
                    handle.write(f"\n--- GPU retry after {delay}s ---\n".encode("utf-8"))
                result = subprocess.run(
                    command, cwd=cwd, env=env, timeout=timeout, stdout=handle, stderr=subprocess.STDOUT
                )
            text = log.read_text(encoding="utf-8", errors="replace") if result.returncode else ""
        last = result
        if result.returncode == 0:
            return result
        if not gpu or not gpu_busy(text) or attempt == len(delays) - 1:
            if check:
                raise subprocess.CalledProcessError(result.returncode, command, output=text)
            return result
    return last

def vault_po(vault, iri):
    query = f"SELECT ?p ?o WHERE {{ <{iri}> ?p ?o }}"
    raw = native(HERE, ["sparql", "--vault", vault, "--query", query, "--format", "json", "--limit", "24"])
    facts = json.loads(raw.stdout)
    bindings = facts.get("bindings", [])
    labels = []
    for row in bindings:
        pred = str(row.get("?p", ""))
        obj = str(row.get("?o", "")).removesuffix("@en")
        if (
            pred.endswith("#label")
            or pred.endswith("/label")
            or pred.endswith("preferred_name")
            or pred.endswith("synonym")
            or pred.endswith("hasExactSynonym")
        ):
            labels.append(obj)
    return {
        "vault": pin(vault),
        "iri": iri,
        "predicateObjectKeys": ["?p", "?o"],
        "returned": facts.get("returned", len(bindings)),
        "labels": labels,
        "sample": bindings[:6],
    }
if __name__ == '__main__' and '--probe' in sys.argv:
    probe()

def read_label(vault, iri, label):
    query = ("SELECT ?p ?label WHERE { "
             f"<{iri}> ?p ?label }}")
    result = native(HERE,["sparql","--vault",vault,"--query",query,"--format","json","--limit",180])
    bindings = json.loads(result.stdout).get("bindings",[])
    labels = [str(row["?label"]).removesuffix("@en") for row in bindings
              if str(row.get("?p","")).endswith(("#label","preferred_name","hasExactSynonym"))]
    if label.casefold() not in {x.casefold() for x in labels}:
        raise ValueError(f"Missing {label} at {iri}: {labels}")
    return {"vault":pin(vault),"iri":iri,"requiredLabel":label,"returnedLabels":labels}

def confirm_identity():
    return [read_label(vault,iri,label) for key,fma,fl,uberon,ul in REFERENCES
            for vault,iri,label in (
                (VAULT_FMA,f"http://purl.org/sig/ont/fma/fma{fma}",fl),
                (VAULT_UBERON,f"http://purl.obolibrary.org/obo/UBERON_{uberon}",ul),
            )]

def rdf_header():
    return HEADER + f"""@prefix a: <{NS}> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix fma: <http://purl.org/sig/ont/fma/> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
"""

def overlay_n3():
    from semantics import n3
    return n3()


def overlay_shacl():
    return rdf_header()+"""@prefix sh: <http://www.w3.org/ns/shacl#> .
a:LateFetalMaturationShape a sh:NodeShape ; sh:targetClass a:LateFetalMaturation ;
    sh:property a:ThreeCavityProperty, a:ThreeStageProperty .
a:ThreeCavityProperty a sh:PropertyShape ; sh:path a:lumenCavity ; sh:minCount 3 ; sh:maxCount 3 ; sh:nodeKind sh:IRI .
a:ThreeStageProperty a sh:PropertyShape ; sh:path a:hasStage ; sh:minCount 3 ; sh:maxCount 3 ; sh:nodeKind sh:IRI .
a:NamedSectionShape a sh:NodeShape ; sh:targetClass a:NamedSection ; sh:property a:SelectedLumenProperty .
a:SelectedLumenProperty a sh:PropertyShape ; sh:path a:sectionLumen ; sh:minCount 1 ; sh:maxCount 1 ; sh:nodeKind sh:IRI .
"""


def overlay_shex():
    return HEADER+f'''PREFIX a: <{NS}>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
<FetalAnchor> {{
    a:gestationalMinWeek xsd:integer ;
    a:gestationalMaxWeek xsd:integer ;
    a:hasStage IRI {{3}} ;
    a:lumenCavity IRI {{3}}
}}
<Section> {{ a:sectionKey xsd:string ; a:sectionLumen IRI }}
'''

def overlay_rules():
    return rdf_header()+'''{ ?part a:partOf ?parent . ?parent a:partOf ?ancestor . }
=> { ?part a:partOf ?ancestor . } .
{ ?start a:directlyDrainsTo ?middle . ?middle a:directlyDrainsTo ?end . }
=> { ?start a:drainsToward ?end . } .
{ ?start a:directlyDrainsTo ?middle . ?middle a:drainsToward ?end . }
=> { ?start a:drainsToward ?end . } .
'''

def overlay_authorship():
    return rdf_header()+f'<{ASSET_IRI}> dct:creator "Timothy Charles Holborn" ; dct:rights "{RIGHTS}" ; dct:license <{LICENSE_IRI}> .\n'

def overlay_manifest():
    sections = []
    for name,plane,cavity,label in PLANES:
        sections.extend([f"  - key: {name}",f"    rosterSection: {name}",f"    displayLabel: {label}",
                         f"    plane: [{','.join(map(fmt,plane))}]",f"    offsetM: {fmt(plane[3])}",
                         "    angleDegrees: 0","    reason: Prescribed orientation at the named compartment",
                         f'    cavity: "{CAVITIES[cavity]}"'])
    return HEADER+f"""schema: yaml-ld-q42/v2
assetId: "{ASSET_IRI}"
asset_id: "{ASSET_IRI}"
jobId: {JOB}
type: LateFetalMaturation
status: engineering-candidate
qualityProfile: production16
frame:
  unit: metre
  axes: [fetal left, cranial, anterior]
ageBasis: obstetric gestational weeks
gestationalReferenceWeeks: [28, 34, 40]
canonicalGeometryWeek: 40
physics:
  developmentalInterpolation: discrete teaching stages
asset:
  geometry: {SLUG}.10d
  field: {SLUG}.sdfb
  semantics: semantics/element.q42
hmc:
  geometry: outputs/{SLUG}.10d
  field: outputs/{SLUG}.sdfb
  semanticVault: outputs/semantics/{SLUG}.q42
  sections: outputs/sections
sections:
{chr(10).join(sections)}
strata:
  L0: Signed distance to the visceral and lumen interfaces
  L1: SKL2 fetal flexion, regional registration and cavity identifiers
  L2: No blood-flow or tissue-deformation simulation
  L3: No molecular kinetics in geometric teaching model
  L4: Cerebral sulcation, posterior fossa, terminal pulmonary sacs and fetal gut
  L5: Registered craniosomatic and thoracoabdominal topography
  L6: L6QuantumPhysics
  L6QuantumPhysics: Outside geometric teaching scope
rights:
  copyright: {RIGHTS}
  license: {LICENSE}
  licenseIri: {LICENSE_IRI}
"""

def overlay_species():
    from semantics import species
    return species()


def sparql_read(folder,vault,query):
    native_result = native(folder,["sparql","--vault",vault,"--query",query,"--format","json","--limit",1000])
    result = json.loads(native_result.stdout)
    return result.get("bindings",[])

def prepare_overlay(ontology):
    folder = package_dir()
    docs = {
        "source.vibe":overlay_vibe()[0],
        "element.n3":overlay_n3(),"element.shacl.ttl":overlay_shacl(),"element.shex":overlay_shex(),
        "partonomy-rules.n3":overlay_rules(),"authorship.n3":overlay_authorship(),
        "rights/authorship.n3":overlay_authorship(),"manifest.q42.yaml":overlay_manifest(),
        "species.md":overlay_species(),
    }
    for name,doc in docs.items():
        write_text(folder/name,doc)
    write_json(folder/"source-register.json",{
        "copyright":RIGHTS,"license":LICENSE,"licenseIri":LICENSE_IRI,
        "synth":pin(SYNTH),"ontologyReadback":ontology,
        "evidence":[{"url":url,"year":year} for url,year,_ in SOURCES],
        "nativeMethodPredecessors":[
            {"asset":pin(HERE.parent.parent/"anatomy-wave62/fetal-early-organs-r2/author.py"),
             "use":"Staged fetal geometry, registered anatomy axes and deterministic package pipeline"},
            {"asset":pin(HERE.parent.parent/"anatomy-wave65/fetal-mid-late-shunts-r2/shunts.py"),
             "use":"Native coordinate-indexed bifurcation weld topology adapted to airways"},
            {"asset":pin(HERE.parent.parent/"anatomy-wave66/maternal-base-pelvis-r2/author.py"),
             "use":"Co-framed native section registration and occupancy-aware lattice checks"},
        ],
        "clinicalEvidenceScope":"New GA28, GA34 and GA40 teaching anatomy. No donor mesh reused.",
    })
    p,f,l = f"<{NS}sectionKey>",f"<{NS}sectionLumen>",f"<{NS}plane>"
    query = f"SELECT ?section ?name ?lumen ?plane WHERE {{ ?section {p} ?name . ?section {f} ?lumen . ?section {l} ?plane . }}"
    vaults = []
    triple_query = "SELECT ?s ?p ?o WHERE { ?s ?p ?o }"
    for base in ("element",SLUG):
        vault = folder/f"{base}.q42"
        if not vault.exists():
            native(folder,["compile","--source",folder/"element.n3","--out",vault,"--format","n3"],
                   folder/f"{base}-compile.log")
        sections = sparql_read(folder,vault,query)
        assert sorted((row["?name"],row["?lumen"].strip("<>")) for row in sections) == sorted(
            (name,CAVITIES[cavity]) for name,_,cavity,_ in PLANES), sections
        vaults.append({"vault":pin(vault),"sections":sections,
                       "tripleReadback":sparql_read(folder,vault,triple_query)})
    graphs = [sorted(json.dumps(row,sort_keys=True) for row in v["tripleReadback"]) for v in vaults]
    assert graphs[0] == graphs[1], (len(graphs[0]),len(graphs[1]))
    write_json(folder/"semantic-parity.json",{
        "copyright":RIGHTS,"license":LICENSE,"licenseIri":LICENSE_IRI,
        "parity":True,"tripleCount":len(graphs[0]),"byteEqual":sha(folder/"element.q42")==sha(folder/f"{SLUG}.q42"),
        "namedSectionQuery":query,"graphs":vaults,
    })

def phase_folder(index):
    return package_dir()/("fields-full","fields-fossa","fields-air","fields-gut")[index]


def split_pass(index):
    folder = phase_folder(index)
    vibe,entries = overlay_vibe(index)
    export = run_native_source(folder,vibe)
    return [(f"retained/{key}",Path(key).suffix[1:],key,export/key) for key in entries]

def stage_pass(stage):
    folder = package_dir()/"stage-sources"/f"ga{stage}"
    vibe,entries = overlay_vibe(stage=stage)
    export = run_native_source(folder,vibe)
    return [(f"retained/stages/ga{stage}/{key}","10d",f"stages/ga{stage}/{key}",export/key) for key in entries]

def produce_overlay():
    folder = package_dir()
    hmc = folder/f"{SLUG}.hmc"
    export = folder/"export"
    leaf,field = export/f"{SLUG}.10d",export/f"{SLUG}.sdfb"
    if hmc.is_file():
        return identity_from_10d(leaf),leaf,field,hmc
    for i in range(4):
        phase_folder(i).mkdir(parents=True,exist_ok=True)
    for stage in STAGES:
        (folder/"stage-sources"/f"ga{stage}").mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(split_pass,i) for i in range(4)]
        jobs.extend(pool.submit(stage_pass,stage) for stage in STAGES)
        retained = [row for job in jobs for row in job.result()]
    bindings = [(filename,kind,key,folder/filename) for filename,kind,key in OVERLAY_INPUTS]
    bindings += retained
    for i in range(4):
        source = phase_folder(i)/"source.vibe"
        bindings.append((f"section-source-{i}.vibe","vibe",f"authoring/section-source-{i}.vibe",source))
    rows = [f'{{key: "{key}", kind: "{kind}", input: "{input_key}"}}' for input_key,kind,key,_ in bindings]
    pack = folder/"repack.vibe"
    write_text(pack,HEADER.replace("# ","// ")+"let mut asset = {files: [\n"+",\n".join(rows)+"\n]};\n")
    preflight(pack.read_text(encoding="utf-8"))
    args = ["produce","--profile","files","--quality-profile","production16",
            "--source",pack,"--out",hmc,"--export-dir",export,"--present",folder/f"{SLUG}.html"]
    for key, kind, source in dict.fromkeys((key,kind,source) for key,kind,_,source in bindings):
        args += ["--input",key,kind,source]
    native(folder,args,folder/"repack.log")
    return identity_from_10d(leaf),leaf,field,hmc



def mesh_sections(path):
    """Read canonical quantized vertices and the native index buffer."""
    data = path.read_bytes()
    table, count = unpack_from("<II",data,56)
    start, length = next(
        unpack_from("<II", data, table+24*i+4) for i in range(count)
        if data[table+24*i] == 1
    )
    mesh = data[start:start+length]
    flags, verts, tris = unpack_from("<H2xII",mesh,0)
    positions = [unpack_from("<3H",mesh,40+6*i) for i in range(verts)]
    face_format = "<3H" if flags & 1 else "<3I"
    width = 6 if flags & 1 else 12
    faces = [unpack_from(face_format,mesh,40+6*verts+width*j) for j in range(tris)]
    mins = unpack_from("<3f",mesh,12)
    maxs = unpack_from("<3f",mesh,24)
    return positions, faces, mins, maxs

def reopen_overlay():
    heartbeat()
    folder = package_dir()
    hmc = folder / f"{SLUG}.hmc"
    strict = folder / "strict" / f"{SLUG}.hmc"
    export = folder / "strict" / "export"
    present = folder / "strict" / f"{SLUG}.html"
    strict.parent.mkdir(exist_ok=True)
    if not strict.exists():
        if export.exists() or present.exists():
            raise SystemExit(f"create-only refuse {strict} or {export} or {present}")
        native(
            folder,
            ["produce", "--reopen", hmc, "--out", strict, "--export-dir", export, "--present", present],
            folder / f"{RUN}-reopen.log",
            timeout=1800,
            gpu=True,
        )
    return sha(hmc) == sha(strict), strict

def preview_overlay():
    heartbeat()
    folder = package_dir()
    out = folder / "preview"
    leaf = folder / "export" / f"{SLUG}.10d"
    if out.exists():
        return out
    native(
        folder,
        [
            "preview",
            "--asset",
            leaf,
            "--out",
            out,
            "--hmc",
            folder / f"{SLUG}.hmc",
            "--asset-key",
            f"outputs/{SLUG}.10d",
        ],
        folder / f"{RUN}-preview.log",
        timeout=900,
        gpu=True,
    )
    return out

def verify_overlay():
    folder = package_dir()
    log = folder / f"{RUN}-verify.log"
    native(folder, ["verify-outputs", folder / "export"], log, timeout=180)
    assert json.loads(log.read_text(encoding="utf-8"))["overall_technical_status"]=="pass"
    return log

def validate_overlay(leaf):
    run=package_dir()
    model_inputs = {
        "height_or_length_m": (sum(abs(v) for v in [mesh_sections(leaf)[2][1],mesh_sections(leaf)[3][1]]), "Derived"),
        "body_mass_kg": ("Unmeasured in the dissection reference", "ModelAssumption"),
        "cortical_bmd_g_cm3": ("Unmeasured in the gross geometry reference", "ModelAssumption"),
        "kinematic_solver_regime": ("SKL2 static late-fetal reference flexion; numerical dynamics outside scope", "ModelAssumption"),
        "joint_swing_twist_limits": ([j["swingTwistRadians"] for j in rig_children(leaf)], "Derived"),
        "musculotendon_actuation_pathways": ("Unmeasured excitation and contraction timing", "ModelAssumption"),
        "multiscale_strata_l0_l6": (["L0","L1","L2","L3","L4","L5","L6QuantumPhysics"], "Derived"),
    }
    payload = {
        "subject_class":"HumanAnatomy",
        "asset_10d_path":str(run/"export"/f"{SLUG}.10d"),
        "fields":[{"name":name,"value":value,"claim_basis":basis}
                  for name,(value,basis) in model_inputs.items()],
        "data_ttl":(run/"element.n3").read_text(encoding="utf-8"),
        "shapes_ttl":(run/"element.shacl.ttl").read_text(encoding="utf-8"),
    }
    write_json(run/"parameter-ledger.json",{"copyright":RIGHTS,"license":LICENSE,"licenseIri":LICENSE_IRI,"subjectClass":"HumanAnatomy","fields":payload["fields"],"measuredGeometry":identity_from_10d(leaf),"unknowns":["Donor-specific mass", "Mineral density", "Tissue load, neuromuscular actuation and subject-specific motion"]})
    requests = [
        {"jsonrpc":"2.0","id":1,"method":"initialize","params":{
            "protocolVersion":"2025-03-26","capabilities":{},
            "clientInfo":{"name":"wave67-late-fetal-maturation-author","version":"1"}}},
        {"jsonrpc":"2.0","method":"notifications/initialized"},
        {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{
            "name":"synth_validate_model","arguments":payload}},
    ]
    if sha(SYNTH) != SYNTH_SHA:
        raise RuntimeError("Pinned Synth executable digest changed")
    env = dict(os.environ, SYNTH_INPUT_ROOT=r"C:\github", SYNTH_OUTPUT_ROOT=str(HERE))
    result = subprocess.run([str(SYNTH),"mcp"],cwd=HERE,env=env,
                            input="\n".join(map(json.dumps,requests))+"\n",
                            capture_output=True,encoding="utf-8",timeout=180)
    (run/"validate.log").write_text(result.stdout+"\n"+result.stderr,encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"Pinned Synth validation failed, see {run/'validate.log'}")
    messages = [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
    response = next(message for message in messages if message.get("id") == 2)
    if response.get("error") or response["result"].get("isError"):
        raise RuntimeError(f"Pinned Synth model validation error: {response}")
    content = response["result"].get("structuredContent")
    if content is None:
        content = json.loads(response["result"]["content"][0]["text"])
    if content.get("status") != "pass":
        raise RuntimeError(f"Pinned Synth model validation did not pass, see {run/'validate.log'}")
    assert content["shacl_extension_validation"]["conforms"],content
    receipt=run/"native-model-validation.json"
    write_json(receipt,content,overwrite=True)
    return receipt

def cut_contours(surface, plane, all_areas=False):
    """Measure closed cavity contours in the native triangle surface."""
    pivot = max(range(3), key=lambda axis: abs(plane[axis]))
    axes = [axis for axis in range(3) if axis != pivot]
    graph = defaultdict(set)
    for triangle in surface:
        values = [sum(p[i]*plane[i] for i in range(3)) + plane[3] for p in triangle]
        hits = set()
        for i in range(3):
            j = (i + 1) % 3
            if (values[i] < 0) == (values[j] < 0):
                continue
            t = values[i] / (values[i] - values[j])
            hits.add(tuple(round((triangle[i][axis] + t*(triangle[j][axis] - triangle[i][axis])) * 1e8)
                           for axis in axes))
        if len(hits) == 2:
            first, second = hits
            graph[first].add(second)
            graph[second].add(first)
    remaining = set(graph)
    loops = []
    open_vertices = sum(len(neighbors) != 2 for neighbors in graph.values())
    while remaining:
        first = min(remaining)
        stack, component = [first], {first}
        while stack:
            point = stack.pop()
            unseen = graph[point] - component
            component.update(unseen)
            stack.extend(unseen)
        remaining.difference_update(component)
        if len(component) < 3 or any(len(graph[point]) != 2 for point in component):
            continue
        points, visited = [first], {first}
        previous, point = first, min(graph[first])
        while point not in visited:
            points.append(point)
            visited.add(point)
            following, = graph[point] - {previous}
            previous, point = point, following
        if point != first or visited != component:
            raise ValueError("Closed mesh section failed to trace a simple polygon")
        pairs = list(zip(points, points[1:] + points[:1]))
        moments = [(a[0]*b[1]-a[1]*b[0], a, b) for a, b in pairs]
        twice_area = sum(c for c, _, _ in moments)
        if abs(twice_area) < 1:
            continue
        xyz = [0.0, 0.0, 0.0]
        for k, axis in enumerate(axes):
            xyz[axis] = sum(c*(a[k]+b[k]) for c, a, b in moments) * 1e-8 / (3*twice_area)
        xyz[pivot] = -(plane[3] + sum(plane[axis]*xyz[axis] for axis in axes)) / plane[pivot]
        area = abs(twice_area) * 0.5 * 1e-10 / abs(plane[pivot])
        loops.append((points, {"centroidM": xyz, "areaMm2": area}))

    def contains(polygon, point):
        x, y = point
        inside = False
        for p, q in zip(polygon, polygon[1:] + polygon[:1]):
            if (p[1] > y) != (q[1] > y):
                inside ^= x < p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])
        return inside

    cavities = [meta for polygon, meta in loops
                if sum(contains(outer, polygon[0]) for outer, other in loops
                       if other["areaMm2"] > meta["areaMm2"]) % 2]
    report={"openVertices":open_vertices,"wallAndCavityContourCount":len(loops),"cavities":cavities}
    if all_areas:
        report["allContourAreasMm2"]=[meta["areaMm2"] for _,meta in loops]
    return report
def cavity_iri_gate(leaf, run):
    folder = package_dir()
    string_bytes = section_bytes(leaf,8)
    assert string_bytes.startswith(b"CBLD"), "Missing canonical semantic string table"
    iri_hits = {iri:iri.encode("utf-8") in string_bytes for iri in CAVITIES}
    sections = []
    for name,plane,index,label in PLANES:
        path = folder/"export"/"sections"/f"{name}.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        source = folder/"export"/f"{NAMED_CAVITY_FRAGMENTS[index][1:]}.10d"
        wall_count = doc.get("cut_wall_triangles",0)
        lumen_count = doc.get("lumen_triangles",0)
        picks = [group for group in doc["pick_groups"] if group["surface_region"] == 2]
        sections.append({
            "key":name,"path":path.as_posix(),"displayLabel":label,"plane_abcd":doc["plane_abcd"],
            "offsetM":plane[3],"angleDegrees":0,"reason":"Rule 9b: exact frame with the native regional wall isolated from the full dissection.",
            "expectedLumenIri":CAVITIES[index],"source":pin(source),"sourceShaBound":doc["source_sha256"] == sha(source),
            "wall_triangles":wall_count,"lumen_triangles":lumen_count,"lumenPicks":picks,
            "pass":wall_count>=200 and lumen_count>=350 and len(picks)==1
                   and picks[0]["iri"]==CAVITIES[index] and doc["source_sha256"]==sha(source)
                   and all(abs(x-y)<1e-8 for x,y in zip(plane,doc["plane_abcd"])),
        })
    return {"primary10dFullIris":iri_hits,"sections":sections,
            "pass":all(iri_hits.values()) and all(s["pass"] for s in sections)}

def mesh_surface(path):
    quantized,faces,lo,hi = mesh_sections(path)
    points = [tuple(a+(b-a)*q/65535 for q,a,b in zip(p,lo,hi)) for p in quantized]
    return [tuple(points[i] for i in tri) for tri in faces]

def topology_probe(path):
    vertices,faces,lo,hi = mesh_sections(path)
    counts = Counter()
    signs = Counter()
    adjacent = defaultdict(set)
    degenerate = 0
    for f in faces:
        triangle = [vertices[i] for i in f]
        if len(set(triangle))<3:
            degenerate += 1
            continue
        for a,b in zip(triangle,triangle[1:]+triangle[:1]):
            edge = tuple(sorted((a,b)))
            counts[edge] += 1
            signs[edge] += 1 if a<b else -1
            adjacent[a].add(b)
            adjacent[b].add(a)
    unseen = set(adjacent)
    components = []
    lookup = {}
    while unseen:
        root = unseen.pop()
        stack = [root]
        component = [root]
        index = len(components)
        lookup[root] = index
        while stack:
            point=stack.pop()
            fresh = adjacent[point]&unseen
            stack.extend(fresh)
            component.extend(fresh)
            lookup.update((p,index) for p in fresh)
            unseen.difference_update(fresh)
        bounds = [[lo[a]+(hi[a]-lo[a])*func(q[a] for q in component)/65535 for a in range(3)]
                  for func in (min,max)]
        components.append({"vertices":len(component),"boundsM":bounds,"signedVolumeMm3":0.0,
                           "openEdges":0,"nonmanifoldEdges":0,"windingDefects":0})
    for (a,b),count in counts.items():
        comp = components[lookup[a]]
        comp["openEdges"] += count==1
        comp["nonmanifoldEdges"] += count>2
        comp["windingDefects"] += signs[(a,b)]!=0
    for a,b,c in mesh_surface(path):
        q = tuple(round((v-u)*65535/(w-u)) for v,u,w in zip(a,lo,hi))
        cross = (b[1]*c[2]-b[2]*c[1], b[2]*c[0]-b[0]*c[2], b[0]*c[1]-b[1]*c[0])
        components[lookup[q]]["signedVolumeMm3"] += 1e9*sum(x*y for x,y in zip(a,cross))/6
    negative = sum(c["signedVolumeMm3"]<0 for c in components)
    strict = len(components)==9 and negative==3 and degenerate==0 and all(
        not(c["openEdges"] or c["nonmanifoldEdges"] or c["windingDefects"]) for c in components)
    return {"triangles":len(faces),"degenerateTriangles":degenerate,"components":components,
            "negativeComponents":negative,"pass":strict}


FIELD_LANDMARKS=(
    (
        (("cisterna-magna",(0,93,-8)),("median-outlet",(0,100,-5)),("fourth-ventricle",(0,111,-2)),("upper-ventricular-recess",(0,118,0))),
        (("ventral-pons",(0,109,9)),("posterior-cerebellar-relief",(0,110,-19))),
    ),
    (
        (("trachea",(0,60,6)),("carina",(0,36,6)),("left-main-bronchus",(10,22,6)),("right-main-bronchus",(-11,22,6)),
         ("left-pouch",(25,0,6)),("right-pouch",(-26,0,6))),
        (("anterior-tracheal-wall",(0,54,12)),("left-parenchyma",(29,2,16)),("right-parenchyma",(-28,1,16))),
    ),
    (
        (("rectal-ampulla",(0,-84,-2)),("left-residual-around-meconium",(8,-72,0)),
         ("right-residual-around-meconium",(-5,-72,0)),("sigmoid",(15,-48,10)),("superior-crop",(8,-35,5))),
        (("luminal-meconium",(4,-61,3)),("sigmoid-wall",(12,-51,18)),("ampullary-wall",(-11,-77,-2))),
    ),
)


def decode_field(field):
    raw=field.read_bytes()
    version,encoding,count=unpack_from("<HBxI",raw,4)
    assert raw[:4]==b"SDFB" and version in (2,3) and encoding==1
    origin=unpack_from("<3f",raw,12)
    spacing=unpack_from("<3f",raw,24)
    scale=unpack_from("<f",raw,36)[0]
    size=tuple(8*n for n in unpack_from("<3I",raw,40))
    stride=(len(raw)-64)//count
    levels=defaultdict(dict)
    for i in range(count):
        start=64+i*stride
        x,y,z,level=unpack_from("<IIIB",raw,start)
        for j,val in enumerate(unpack_from("<512h",raw,start+64)):
            occupied=bool(raw[start+1088+j//8] & (1 << (j%8)))
            value=val*scale if val else (-scale/4 if occupied else scale/4)
            levels[level][(x*8+j%8,y*8+j//8%8,z*8+j//64)]=value
    top=max(levels)
    factor=2**top
    spacing=tuple(value/factor for value in spacing)
    size=tuple((count-1)*factor+1 for count in size)

    def distance(cell,level=top):
        if level==0:
            return levels[0].get(cell,32767*scale)
        exact=levels[level].get(cell)
        if exact is not None:
            return exact
        weights=[[(v//2,1)] if v%2==0 else [(v//2,.5),(v//2+1,.5)] for v in cell]
        return sum(wx*wy*wz*distance((x,y,z),level-1)
                   for (x,wx),(y,wy),(z,wz) in product(*weights))

    def cell_at(point):
        return tuple(round((p*.001-o)/d) for p,o,d in zip(point,origin,spacing))
    return size,spacing,top,distance,cell_at


def field_probe(field,scope):
    size,spacing,top,distance,cell_at=decode_field(field)
    anchors,walls=FIELD_LANDMARKS[scope]
    steps=tuple(tuple(sign*v for v in direction)
                for direction in product((0,1),repeat=3) if any(direction) for sign in (-1,1))
    designated=[(tag,point,cell_at(point)) for tag,point in anchors]
    seed=designated[0][2]
    queue=deque([seed]) if distance(seed)>0 else deque()
    visited=set(queue)
    open_boundary=False
    while queue:
        cell=queue.popleft()
        if any(v in (0,n-1) for v,n in zip(cell,size)):
            open_boundary=True
            break
        for step in steps:
            neighbor=tuple(a+b for a,b in zip(cell,step))
            if all(0<=v<n for v,n in zip(neighbor,size)) and neighbor not in visited and distance(neighbor)>0:
                visited.add(neighbor)
                queue.append(neighbor)
    reads=[{"landmark":tag,"pointMm":p,"cell":cell,"signedDistanceM":distance(cell),"connected":cell in visited}
           for tag,p,cell in designated]
    witnesses=[{"landmark":tag,"pointMm":point,"signedDistanceM":distance(cell_at(point))}
               for tag,point in walls]
    return {"cavityIri":CAVITIES[scope],"spacingM":spacing,"latticeSize":size,"refinementLevel":top,
            "neighbors":14,"openBoundary":open_boundary,"positiveNodesDiscovered":len(visited),
            "anchors":reads,"tissueWitnesses":witnesses,"pass":not open_boundary and
            all(x["connected"] for x in reads) and all(x["signedDistanceM"]<0 for x in witnesses)}


def write_handoff(meta, leaf, field, hmc, match, strict, preview, verify_log, cuts, receipt, cavity_gate):
    folder = package_dir()
    paths = [Path(__file__),leaf,field,hmc,strict,folder/"semantic-parity.json",folder/"source-register.json",
             verify_log,receipt]
    paths.extend(folder/name for name,_,_ in OVERLAY_INPUTS)
    paths.extend(preview.glob("*-view-assumed.png"))
    paths.extend(HERE/name for name in ("profiles.py","airway_junction.py","semantics.py","crossings.py"))
    for directory in ("fields-full","fields-fossa","fields-air","fields-gut","stage-sources","stage-previews"):
        paths.extend(p for p in (folder/directory).rglob("*") if p.is_file() and p.suffix != ".lock")
    paths.extend(folder/"export"/f"sections/{key}.json" for key,_,_,_ in PLANES)
    paths.extend(p for p in (folder/"export"/"stages").rglob("*.10d"))
    paths.extend(p for p in (folder/"export"/"controls").iterdir() if p.is_file())
    paths.extend(folder/name for name in ("validate.log","parameter-ledger.json","native-model-validation.json",
                                          "canonical-preview.log","canonical-reopen.log"))
    for fragment in NAMED_CAVITY_FRAGMENTS:
        paths.extend(folder/"export"/f"{fragment[1:]}.{suffix}" for suffix in ("10d","sdfb"))
    paths.extend((folder/"repack.vibe",folder/"repack.log"))
    observations = [
        "GA40 dorsal craniosomatic dissection with independent GA28 and GA34 named teaching stages, exposed hemispheres, pontocerebellar contour, pulmonary lobes, GI and paired gonadal positions.",
        "The three roster planes are retained on the full field. Co-framed regional sections bind the correct cavity IRI. A separate distal sigmoid and rectal section records the residual space around the retained meconium material.",
        "The native fields represent selected liquid-filled airway and CSF lumina and the intestinal cavity. GA28-to-GA40 terminal pouch recesses model the saccular-to-early-alveolar transition at macroscopic teaching scale.",
        "The male gonadal position example depicts selected anatomical states. SKL2 serializes static flexion angle ranges and segment hierarchy. The package makes no dynamics, donor sequence or clinical diagnosis claim.",
    ]
    write_json(HERE/"producer-handoff.json",{
        "copyright":RIGHTS,"license":LICENSE,"licenseIri":LICENSE_IRI,
        "job":JOB,"assetId":ASSET_IRI,"producer":PRODUCER,"candidateRun":RUN,
        "memberKey":f"outputs/{SLUG}.10d","reopenMatch":match,
        "observations":observations,"identity":meta,"sections":cuts,"cavityIriGate":cavity_gate,
        "artifacts":[pin(p.resolve()) for p in dict.fromkeys(paths)],
    })

def geometry_record(path,expected_negative,screen=False):
    data=topology_probe(path)
    clean=not data["degenerateTriangles"] and all(
        not any(part[k] for k in ("openEdges","nonmanifoldEdges","windingDefects")) for part in data["components"])
    data.update({"source":pin(path),"expectedInteriorComponents":expected_negative,
        "pass":clean and data["negativeComponents"]==expected_negative})
    if screen:
        vertices,faces,lo,hi=mesh_sections(path)
        points=[tuple(a+(b-a)*q/65535 for q,a,b in zip(point,lo,hi)) for point in vertices]
        crossing=surface_pair_screen(points,faces)
        data["properCrossingScreen"]=crossing
        data["pass"] &= crossing["crossingPairs"]==0
    return data


def validate_sections(folder,leaf,sources):
    records=[]
    for name,plane,index,label in PLANES:
        source=sources[index]
        regional=cut_contours(mesh_surface(source),plane)
        if index==2:
            meconium=folder/"export/stages"/"ga40/meconium.10d"
            deposit=cut_contours(mesh_surface(meconium),plane,all_areas=True)
            regional["retainedMeconiumAreaMm2"]=sum(deposit["allContourAreasMm2"])
            regional["residualPositiveAreaMm2"]=sum(c["areaMm2"] for c in regional["cavities"])-regional["retainedMeconiumAreaMm2"]
        complete=cut_contours(mesh_surface(leaf),plane)
        records.append({"name":name,"plane":plane,"target":CAVITIES[index],"regionalContour":regional,
            "fullControlContour":complete,"pass":regional["openVertices"]==0 and len(regional["cavities"])==1})
    registration=[same_source_frame(source,leaf) for source in sources]
    for reg,source in zip(registration,sources):
        reg["sectionSource"]=pin(source)
    full_source=folder/"export/controls/full-source.10d"
    control_mesh_sha=sha256(section_bytes(full_source,1)).hexdigest()
    full_mesh_sha=sha256(section_bytes(leaf,1)).hexdigest()
    assert control_mesh_sha==full_mesh_sha
    controls=[]
    for name,plane,_,_ in PLANES[:3]:
        path=folder/"export/controls"/f"{name}.json"
        doc=json.loads(path.read_text(encoding="utf-8"))
        controls.append({"name":name,"plane":plane,"descriptor":pin(path),"source":pin(full_source),
            "scope":"Full geometry diagnostic. Quantitative individual cavity picks use registered regional sections.",
            "pass":doc["source_sha256"]==sha(full_source) and all(abs(a-b)<1e-8 for a,b in zip(doc["plane_abcd"],plane))})
    return {"contours":records,"registrations":registration,"fullControls":controls,
            "fullGeometrySourceShared":control_mesh_sha==full_mesh_sha,
            "pass":all(r["pass"] for r in (*records,*registration,*controls))}


def stage_receipts(folder):
    registers={}
    for stage in STAGES:
        directory=folder/"export/stages"/f"ga{stage}"
        model=geometry_record(directory/"anatomy.10d",3,screen=True)
        leaves={}
        for name in ("external-craniosomatic-contour","cranial","cisternal-cast","airway-cast","gut-cast","meconium","left-testis"):
            source=directory/f"{name}.10d"
            data=topology_probe(source)
            leaf={"source":pin(source),"signedVolumeMm3":sum(c["signedVolumeMm3"] for c in data["components"]),
                  "boundsM":data["components"][0]["boundsM"]}
            if name in ("external-craniosomatic-contour","cisternal-cast","airway-cast"):
                _,_,lo,hi=mesh_sections(source)
                leaf["axialYSpanMm"]=1000*(hi[1]-lo[1])
            if name=="left-testis":
                leaf["boundingCentreMm"]=[500*(x+y) for x,y in zip(*leaf["boundsM"])]
            leaves[name]=leaf
        parameter_names=("somaticScale","cranialTransverseScale","primaryFoldRelief","secondaryFoldRelief",
                         "terminalPouchAndCisternalMaturation","gonadalStationMmBeforeSomaticScaling","poseParameter")
        registers[f"ga{stage}"]={"anatomy":model,"observed":leaves,
            "profileParameters":dict(zip(parameter_names,STAGES[stage])),"obstetricGestationalWeek":stage}
    return registers


def main():
    folder=package_dir()
    prepare_overlay(confirm_identity())
    meta,leaf,field,hmc=produce_overlay()
    guard=cavity_iri_gate(leaf,RUN)
    match,strict=reopen_overlay()
    preview=preview_overlay()
    for stage in STAGES:
        previews=("anatomy","external-craniosomatic-contour","lung","cranial") if stage!=40 else (
            "cranial","posterior-fossa","cisternal-cast","lung","airway-cast","colon","meconium","external-craniosomatic-contour")
        for name in previews:
            source=folder/"export/stages"/f"ga{stage}"/f"{name}.10d"
            target=folder/"stage-previews"/f"ga{stage}"/name
            if not target.exists():
                native(folder,["preview","--asset",source,"--out",target],target.with_name(f"{name}-preview.log"),gpu=True)
    verify_log=verify_overlay()
    validate_log=validate_overlay(leaf)
    sources=[folder/"export"/f"{fragment[1:]}.10d" for fragment in NAMED_CAVITY_FRAGMENTS]
    registrations=validate_sections(folder,leaf,sources)
    geometry=geometry_record(leaf,3)
    field_reports=[field_probe(folder/"export"/f"{fragment[1:]}.sdfb",i) for i,fragment in enumerate(NAMED_CAVITY_FRAGMENTS)]
    coarse=[field_probe(field,i) for i in range(3)]
    stages=stage_receipts(folder)
    rig=rig_children(leaf)
    receipt=folder/"verification.json"
    write_json(receipt,{"copyright":RIGHTS,"license":LICENSE,"licenseIri":LICENSE_IRI,
        "identity":meta,"cavityIriGate":guard,"registeredSectionEvidence":registrations,
        "topology":geometry,"stageEvidence":stages,"nativeSignedField":field_reports,
        "fullFieldCoarseTargetProbes":coarse,"fullFieldProbeScope":"Whole-dissection signed field. Fine named sample patency measured on co-framed 48-cell fields.",
        "rigJoints":rig,"fieldRecipes":{"full":[56,.004,4],"registeredSections":[48,.004,4]},
        "strictReopen":match,"nativeOutputVerify":pin(verify_log),"nativeModelValidate":pin(validate_log)},overwrite=True)
    assert match and guard["pass"] and registrations["pass"], (match,guard,registrations)
    assert meta["mesh_triangle_count"]>=8000 and all(meta[k] for k in ("has_holo","has_sdfb","has_cbld","has_skl2")) and not meta["has_aref"]
    assert geometry["pass"] and all(row["anatomy"]["pass"] for row in stages.values())
    assert all(s["pass"] for s in field_reports),field_reports
    if RUN=="canonical":
        write_handoff(meta,leaf,field,hmc,match,strict,preview,verify_log,guard["sections"],receipt,guard)


def point_surface_distance(point,surface):
    """Minimum Euclidean distance to oriented native triangles."""
    def sub(a,b):
        return tuple(x-y for x,y in zip(a,b))
    def dot(a,b):
        return sum(x*y for x,y in zip(a,b))
    def segment_distance(a,b):
        ab=sub(b,a)
        fraction=max(0,min(1,dot(sub(point,a),ab)/dot(ab,ab)))
        return sum((p-(x+fraction*d))**2 for p,x,d in zip(point,a,ab))
    closest=float("inf")
    for a,b,c in surface:
        ab,ac,ap=sub(b,a),sub(c,a),sub(point,a)
        d00,d01,d11=dot(ab,ab),dot(ab,ac),dot(ac,ac)
        d20,d21=dot(ap,ab),dot(ap,ac)
        den=d00*d11-d01*d01
        if den>1e-30:
            v=(d11*d20-d01*d21)/den
            w=(d00*d21-d01*d20)/den
            if v>=0 and w>=0 and v+w<=1:
                d=sum((p-(x+v*y+w*z))**2 for p,x,y,z in zip(point,a,ab,ac))
                closest=min(closest,d)
                continue
        closest=min(closest,segment_distance(a,b),segment_distance(b,c),segment_distance(c,a))
    return sqrt(closest)


def same_source_frame(source,combined,tolerance=.000012):
    """Prove oriented native face inclusion despite envelope-specific quantization."""
    def native_points(path):
        raw,faces,lo,hi=mesh_sections(path)
        return [tuple(a+(b-a)*q/65535 for q,a,b in zip(p,lo,hi)) for p in raw],faces
    joint,joint_faces=native_points(combined)
    part,part_faces=native_points(source)
    slots=defaultdict(list)
    def cell(p):
        return tuple(round(x/tolerance) for x in p)
    for i,p in enumerate(joint):
        slots[cell(p)].append(i)
    matches=[]
    distances=[]
    for p in part:
        slots_near=(tuple(a+b for a,b in zip(cell(p),d)) for d in product((-1,0,1),repeat=3))
        candidates=[j for v in slots_near for j in slots[v]]
        if not candidates:
            matches.append(-1)
            distances.append(float("inf"))
            continue
        distance,j=min((sum((a-b)**2 for a,b in zip(p,joint[j])),j) for j in candidates)
        distances.append(sqrt(distance))
        matches.append(j)
    oriented=set()
    for a,b,c in joint_faces:
        oriented.update(((a,b,c),(b,c,a),(c,a,b)))
    matched_faces=sum(tuple(matches[i] for i in f) in oriented for f in part_faces)
    return {"part":pin(source),"combined":pin(combined),"matchedFaces":matched_faces,"sourceFaces":len(part_faces),
            "maxVertexResidualM":max(distances),"quantizationToleranceM":tolerance,
            "pass":matched_faces==len(part_faces) and max(distances)<=tolerance}


def q_hash(iri):
    value=0xcbf29ce484222325
    for byte in iri.encode("utf-8"):
        value=((value ^ byte)*0x100000001b3) & 0xffffffffffffffff
    return value & 0x0fffffffffffffff


def rig_children(leaf):
    rig=section_bytes(leaf,0x10)
    assert rig[:4]==b"SKL2"
    version,_,count=unpack_from("<HHH",rig,4)
    intended=rig_records()
    assert version==2 and count==len(intended) and len(rig)>=32+64*count
    records=[]
    for i,(key,parent,length,swing,twist) in enumerate(intended):
        iri=key if key.startswith("urn:") else ASSET_IRI+"#"+key
        offset=32+64*i
        joint_id,parent_index=unpack_from("<QH",rig,offset)
        angles=unpack_from("<4f",rig,offset+16)
        length_native=unpack_from("<f",rig,offset+40)[0]
        valid=(joint_id==q_hash(iri) and parent_index==(parent if parent is not None else 65535)
               and all(abs(x-y)<1e-6 for x,y in zip(angles,(swing,swing,twist,twist)))
               and abs(length_native-length)<1e-6)
        records.append({"iri":iri,"hash64":f"{joint_id:016x}","parentIndex":parent_index,
                        "swingTwistRadians":angles,"lengthM":length_native,"pass":valid})
    assert all(j["pass"] for j in records),records
    return records


def section_bytes(path, want):
    data = path.read_bytes()
    table,count = unpack_from("<II",data,56)
    for i in range(count):
        row = table+24*i
        if data[row]==want:
            pos,size=unpack_from("<II",data,row+4)
            return data[pos:pos+size]
    raise ValueError(f"Missing 10D section {want}")


if __name__ == "__main__" and "--probe" not in sys.argv:
    main()

