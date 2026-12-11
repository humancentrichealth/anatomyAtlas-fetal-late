# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Produce full-field posture rig and archived mixed diagnostics."""
from pathlib import Path
from math import cos, sin
import author as a
import lineage67 as s

def full():
    rows,_=a.build()
    s.CAVITIES=a.CAVITIES
    rows.append(s.seal_invoke("sealed",a.CAVITIES[0],"complete_stage",56))
    rows.append(s.rig_vibe())
    entries={a.SLUG+".10d":"rigged.container_10d",a.SLUG+".sdfb":"sealed.field"}
    return a.run_case("canonical/primary",rows,entries)

def controls():
    rows,_=a.build()
    entries={}
    for i,(name,p) in enumerate(a.PLANES.items()):
        p0=tuple(-p[3]*x for x in p[:3])

        rows.append(f'let tissue_{i}=capability.invoke("hypermedia.manifold.bisect_plane",{{mesh:complete_stage,plane_origin:{list(p0)},plane_normal:{list(p[:3])},clear_inner:false,clear_outer:true,fill_cap:false}});')
        rows.append(s.compile_mesh(f"exact_tissue_{i}",f"tissue_{i}",name))

        entries[name+".10d"]=f"exact_tissue_{i}"
    return a.run_case("canonical/controls-tissue",rows,entries)

if __name__=="__main__":
    from sys import argv
    print({"full":full,"controls":controls}[argv[1]]())

