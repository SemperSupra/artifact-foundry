import sys,json,hashlib,math,collections
from pathlib import Path
def req(b,msg):
 if not b:raise ValueError(msg)
def atlas(root):
 from PIL import Image
 a,b,before,after=[Image.open(root/(n+".png")).convert("RGB") for n in ("tile-a","tile-b","before","after")]
 req(before.size==(64,32) and after.size==(72,36),"atlas dimensions")
 def contamination(im,x,y,color):
  return sum(im.getpixel((x+dx,y+dy))!=color for dx in (-1,0,1) for dy in (-1,0,1))
 req(after.crop((2,2,34,34)).tobytes()==a.tobytes() and after.crop((38,2,70,34)).tobytes()==b.tobytes(),"interior changed")
 left,right=a.getpixel((31,15)),b.getpixel((0,15))
 v0=contamination(before,31,15,left)+contamination(before,32,15,right)
 v1=contamination(after,33,17,left)+contamination(after,38,17,right)
 req(v0==6 and v1==0,"edge sample contamination")
 return {"edge_sample_foreign_pixels_before":v0,"edge_sample_foreign_pixels_after":v1,"interior_exact":True}
def parse(p):
 v=[];f=[]
 for line in p.read_text().splitlines():
  t=line.split()
  if t[0]=="v":v.append(tuple(map(float,t[1:])))
  elif t[0]=="f":f.append(tuple(int(x)-1 for x in t[1:]))
 req(v and f and all(len(set(t))==3 and min(t)>=0 and max(t)<len(v) for t in f),"bad indices")
 edges=collections.Counter(tuple(sorted((t[i],t[(i+1)%3]))) for t in f for i in range(3))
 req(all(n==2 for n in edges.values()),"nonmanifold edge")
 req(len(v)-len(edges)+len(f)==2,"Euler topology")
 maxerr=max(abs(math.sqrt(sum(x*x for x in p))-1) for p in v)
 return v,f,maxerr
def mesh(root):
 v0,f0,e0=parse(root/"before.obj");v1,f1,e1=parse(root/"after.obj")
 req(len(f1)<.45*len(f0) and len(f1)>.25*len(f0),"triangle budget")
 req(e1<.035,"radius error")
 return {"triangles_before":len(f0),"triangles_after":len(f1),"radius_vertex_max_error":e1,"manifold":True,"euler":2}
op,root=sys.argv[1],Path(sys.argv[2])
m=atlas(root) if op=="atlas" else mesh(root)
print(json.dumps({"cell":op,"measurements":m,"files":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.iterdir()) if p.is_file()},"grade_issued":False,"native_runtime":"NOT_RUN"}))
