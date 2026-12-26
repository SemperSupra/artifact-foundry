#!/usr/bin/env python3
"""Original synthetic voxel-object test, no external assets or dependencies."""
import hashlib
import json

# Generator: irregular rear pod wholly occluded in front elevation.
body = {(x,y,z) for x in range(-2,3) for y in range(3) for z in range(3)}
pod = {(x,y,z) for x in (0,1) for y in (3,4) for z in (1,2)}
master = body | pod

# Oracle: manually stipulated silhouette rows, not obtained by projecting master.
# Rows from top to bottom (z=2,1,0); side left-to-right y=0..4.
front = ("#####","#####","#####")
side = ("#####","#####","###..")
# Top rows y=4..0, columns x=-2..2.
top = ("..##.","..##.","#####","#####","#####")
expected = {"front":front, "side":side, "top":top}
expected_count = 45 + 8

def render(voxels):
    p = set(voxels)
    a = {(x,z) for x,y,z in p}
    b = {(y,z) for x,y,z in p}
    c = {(x,y) for x,y,z in p}
    def rows(coords, columns, vertical):
        return tuple("".join("#" if (u,v) in coords else "." for u in columns) for v in vertical)
    return {
        "front": rows(a,range(-2,3),range(2,-1,-1)),
        "side": rows(b,range(5),range(2,-1,-1)),
        "top": rows(c,range(-2,3),range(4,-1,-1)),
    }

def digest(v):
    encoded = json.dumps(sorted(v),separators=(",",":")).encode()
    return hashlib.sha256(encoded).hexdigest()

cases = {
  "baseline": sorted(master),
  "benign_reordering": list(reversed(sorted(master))),
  "hidden_pod_missing": sorted(body),
  "hidden_pod_mirrored": sorted(body | {(-x,y,z) for x,y,z in pod}),
  "internal_void": sorted(master - {(0,1,1)}),
  "visible_corner_removed": sorted(master - {(-2,y,2) for y in range(3)}),
}
expect = {
  "baseline": (True,True,True),
  "benign_reordering": (True,True,True),
  "hidden_pod_missing": (True,False,False),
  "hidden_pod_mirrored": (True,False,False),
  "internal_void": (True,True,False),
  "visible_corner_removed": (False,False,False),
}
out = []
for k,v in cases.items():
    p = set(v)
    actual = render(p)
    mismatches = {name:sum(a!=b for row1,row2 in zip(actual[name],expected[name]) for a,b in zip(row1,row2)) for name in expected}
    f = mismatches["front"] == 0
    multi = all(i==0 for i in mismatches.values())
    geometry = multi and len(p)==expected_count and p==master
    actual_tuple=(f,multi,geometry)
    if actual_tuple != expect[k]:
        raise SystemExit(f"UNEXPECTED {k}: {actual_tuple}, expected {expect[k]}")
    out.append({"case":k,"sha256":digest(p),"voxel_count":len(p),"mismatched_pixels":mismatches,"front_only_accept":f,"multiview_accept":multi,"exact_geometry_accept":geometry})
print(json.dumps({"disposition":"SYNTHETIC_ORACLE_ONLY","controls":out,"all_expected":True},sort_keys=True,indent=2))
