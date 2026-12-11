# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Native coupled developmental stage preparations in a common anatomical frame."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from sys import argv
from math import cos,exp,sin,radians
import lineage67 as s
import native_pipeline as n
from profiles import STAGES, dimensions, y_shapes
from shunts import shapes

ROOT=Path(__file__).resolve().parent
JOB="FETAL-LATE"
PRODUCER="w83-p5-fetal-late-ga28-ga40-complete"
SLUG="human-late-fetal-ga28-to-ga40-gyrified-cortex-saccular-alveolar-lungs-fetal-circulatory-shunts-gonadal-descent-and-epiphyseal-ossification-series-skl2"
ASSET="urn:qualia:anatomy:medical-atlas:development:fetal:"+SLUG+":r3"
WALL=ASSET+"#registered-late-fetal-tissue"
CAVITIES=tuple(ASSET+"#"+x for x in ("late-fetal-gyrified-ventricular-cisternal-csf-lumen","late-fetal-saccular-alveolar-tracheobronchial-lumen","late-fetal-cardiovascular-shunt-and-digestive-lumen"))
s.ASSET_IRI=ASSET
s.WALL=WALL
s.HERE=ROOT
PLANES={
 "midsagittal-ga28-to-ga40-brainstem-thorax-abdomen":(1,0,0,0),
 "coronal-late-fetal-gyrified-brain-and-saccular-lungs":(0,0,1,-.006),
 "axial-late-fetal-pelvic-gonadal-descent":(0,1,0,.071),
}
REGIONS={
 "csf":("posterior_fossa",1,.108,0),
 "airway":("pulmonary_lobes",2,.006,1),
 "bowel":("gastrointestinal",0,.003,2),
 "fo":("heart",0,.0004,2),
 "da":("aortopulmonary_arch",0,.0104,2),
 "dv":("liver",2,.0242,2),
}
SOURCE_OFFSETS={"heart":(0,.006,.035),"aortopulmonary_arch":(0,.006,.035),"liver":(-.029,-.006,.033)}
SHUNT_PARTS={
 "heart":("epicardium","atrial_cast","right_ventricular_cast","left_ventricular_cast"),
 "aortopulmonary_arch":("ductal_wall","ductal_cast"),
 "liver":("hepatic_tissue","venous_cast"),
}

def registered_shunts(age,da_angle=0):
    factor=STAGES[age][0]
    bodies,welded=shapes()
    rows=[]
    for target,parts in SHUNT_PARTS.items():
        offset=SOURCE_OFFSETS[target]
        def transform(rings):
            def map_point(point):
                p=tuple(factor*(.40*x+o) for x,o in zip(point,offset))
                return rotate_da(p,da_angle) if target=="aortopulmonary_arch" else p
            return [[map_point(point) for point in reversed(ring)] for ring in rings]
        for part in parts:
            if part in bodies:
                rings=transform(bodies[part])
                rows.append(s.loft_invoke(part,s.vibe_sections(rings)))
                continue
            identifiers=[]
            for i,(rings,samples) in enumerate(welded[part]):
                rings=transform(rings)
                name=f"{part}_patch_{i}"
                rows.append(s.loft_invoke(name,s.vibe_sections(rings),caps=False,samples=samples))
                if samples==1:
                    clean=name+"_clean"
                    rows.append(f'let {clean} = capability.invoke("hypermedia.manifold.realize_instances", {{instances: {{prototype: {name}, points: [[0,0,0]]}}}});')
                    name=clean
                identifiers.append(name)
            rows.extend((s.assemble_vibe(part+"_pieces",identifiers),s.weld(part,part+"_pieces")))
        prior=parts[0]
        for i,caster in enumerate(parts[1:]):
            output=target if i==len(parts)-2 else target+"_difference_"+str(i)
            rows.append(s.difference_invoke(output,prior,caster))
            prior=output
    return rows

def rotate_da(point,angle):
    x,y,z=point
    t=radians(angle)
    y-=.017
    z-=.035
    return x,.017+y*cos(t)-z*sin(t),.035+y*sin(t)+z*cos(t)

def additions(age, sex):
    factor=STAGES[age][0]
    rings={}
    for side, label in ((1,"left"),(-1,"right")):
        if sex=="female":
            y,x,z={28:(-41,34,24),34:(-57,31,25),40:(-68,27,26)}[age]
            rings[label+"_ovary"]=y_shapes([(y-5,side*x,z,1.1,.9),(y-2,side*x,z,3.3,2.5),(y+2,side*(x+.8),z+.3,3.5,2.3),(y+5,side*(x+1.3),z+.6,1.2,.9)],(factor,)*3,count=32)
        for center_y,x,z,r,identifier in (
          (-47,35,52,2.8,"distal_femoral_center"),
          (-57,40,47,2.4,"proximal_tibial_center"),
        ):
            if age < (34 if identifier.startswith("distal") else 40):
                continue
            rings[label+"_"+identifier]=y_shapes([(center_y+dy,side*x,z,r*k,.85*r*k)
                for dy,k in ((-3,.28),(-2,.80),(0,1),(2,.79),(3,.24))],(factor,)*3,count=28)
        head=STAGES[age][1]
        rings[label+"_pontocerebellar_tract"]=y_shapes([(y,side*x,z,rx,rz) for y,x,z,rx,rz in
            ((99,12,3,.35,.36),(102,14,4,1.2,1.05),(105,17,3,1.8,1.5),(109,20,0,1.7,1.45),(113,21,-3,.6,.64))],
            (head,factor,head),count=28)
        rings[label+"_lateral_ventricle"]=y_shapes([(y,side*x,z,rx,rz) for y,x,z,rx,rz in (
            (139,21,0,1.2,2),(143,20,-1,3,4),(151,19,-3,3.9,4),(159,19,-5,4.4,3.15),(168,21,-7,3.6,2.7),(175,23,-8,2.6,2),(180,24,-7,.9,1))],(head,factor,head),count=36)
    return rings

def build(age=40,sex="male",da_angle=0):
    rows=s.sculpt_vibe(age).splitlines()
    records=additions(age,sex)
    output=[]
    for name,rings in records.items():
        if name.endswith("_lateral_ventricle"):
            rows.append(s.loft_invoke(name,s.vibe_sections([ring[::-1] for ring in rings]),"linear"))
            output.append(name)
            continue
        if name.endswith(("_center","_tract")):
            shell=[]
            for j,ring in enumerate(rings):
                x0=sum(p[0] for p in ring)/len(ring)
                z0=sum(p[2] for p in ring)/len(ring)
                center=(x0,ring[0][1],z0)
                if j in (0,len(rings)-1):
                    neighbor=rings[1 if j==0 else j-1]
                    inner=tuple(sum(p[k] for p in neighbor)/len(neighbor) for k in range(3))
                    center=tuple(.75*a+.25*b for a,b in zip(center,inner))
                shell.append([(center[0]+.66*(x-x0),center[1],center[2]+.66*(z-z0)) for x,y,z in ring])
            rows.append(s.loft_invoke(name,s.vibe_sections(shell),"linear"))
            interface=name+"_interface"
            rows.append(s.loft_invoke(interface,s.vibe_sections([ring[::-1] for ring in rings]),"linear"))
            output.extend((interface,name))
            continue
        rows.append(s.loft_invoke(name,s.vibe_sections(rings),"linear"))
        output.append(name)
    rows.extend(registered_shunts(age,da_angle))
    parts=["dorsal_envelope","cranial","pulmonary_lobes","gastrointestinal",
           "left_flexed_arm","right_flexed_arm","left_flexed_leg","right_flexed_leg",
           *SHUNT_PARTS,*output]
    if sex=="male":
        parts+=["left_testis","right_testis"]
    rows.extend((s.assemble_vibe("full_stage",parts),s.weld("complete_stage","full_stage")))
    return rows,records

def run_case(folder, rows, entries):
    return s.run_native_source(ROOT/folder,s.file_bank(rows,entries))

def geometry(age,sex):
    rows,extra=build(age,sex)
    entries={}
    parts=["complete_stage","posterior_fossa","pulmonary_lobes","gastrointestinal",*SHUNT_PARTS,
           "left_cerebrum","right_cerebrum","left_flexed_leg","right_flexed_leg",*extra]
    if sex=="male":
        parts+=["left_testis","right_testis"]
    for name in parts:
        rows.append(s.compile_mesh("record_"+name,name,name.replace("_","-")))
        entries[name.replace("_","-")+".10d"]="record_"+name
    return run_case(f"native-f/{age}-{sex}",rows,entries)

def field(region,padding=None,angle=0):
    rows,_=build(da_angle=angle)
    source, axis, position, i=REGIONS[region]
    uri=CAVITIES[i]
    plane=tuple(int(axis==index) for index in range(3))+(-position,)
    seal=s.seal_invoke("section_source",uri,source,48,padding if padding else (.003 if region!="da" else .004))
    refinements={"da":[[.003,.010,.024],[.018,.024,.044]],"fo":[[-.003,.002,.031],[.003,.013,.040]],"dv":[[-.029,-.030,.019],[-.020,-.018,.034]]}
    if angle:
        refinements["da"]=[[.003,.003,.019],[.018,.031,.049]]
    if region in refinements:
        seal=seal.replace("narrow_band_voxels: 4.0","narrow_band_voxels: 4.0, refinement_bounds: "+str(refinements[region]))
    rows.extend((seal,
                 s.cut_vibe("section_pick","section_source.asset",plane)))
    return run_case(f"native-f/fields-{region}"+(("-rot"+str(angle) if angle else "-pad3" if padding==.003 else "-refined") if region=="da" else ""),rows,
      {region+".10d":"section_source.asset",region+".sdfb":"section_source.field",region+"/control.json":"section_pick.descriptor"})

if __name__=="__main__":
    if argv[1]=="geometry":
        geometry(int(argv[2]),argv[3])
    elif argv[1]=="field":
        field(argv[2])










