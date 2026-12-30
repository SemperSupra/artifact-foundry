import bpy,sys
from pathlib import Path
out=Path(sys.argv[sys.argv.index("--")+1]);out.mkdir()
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,radius=1)
o=bpy.context.object
def export(name):
 m=o.data;m.calc_loop_triangles()
 with (out/(name+".obj")).open("w") as f:
  for v in m.vertices:f.write("v "+" ".join(f"{c:.9f}" for c in v.co)+"\n")
  for t in m.loop_triangles:f.write("f "+" ".join(str(i+1) for i in t.vertices)+"\n")
export("before")
mod=o.modifiers.new("bounded LOD","DECIMATE");mod.ratio=.35
bpy.ops.object.modifier_apply(modifier=mod.name);export("after")
