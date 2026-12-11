# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Run the archived cardinal diagnostics against the exact selected primary."""
import author as a
import native_pipeline as n
import lineage67 as s
root=a.ROOT/"canonical"
source=root/"primary"/"export"/(a.SLUG+".10d")
out=root/"exact"
out.mkdir(exist_ok=True)
rows=[n.HEADER.replace("# ","// "), 'requires [capability("capability.invoke")];']
entries={}
for i,(name,plane) in enumerate(a.PLANES.items()):
    v="native_"+str(i)
    rows.append(s.cut_vibe(v,'"primary.10d"',plane))
    entries[name+".json"]=v+".descriptor"
deck=out/"source.vibe"
n.write_text(deck,s.file_bank(rows,entries))
if not (out/"source-leaf.hmc").exists():
    n.native(out,["produce","--profile","files","--quality-profile","production16","--source",deck,
      "--input","primary.10d","10d",n.physical_path(source),"--out",out/"source-leaf.hmc","--export-dir",out/"export"],out/"produce.log")
