"""Generate a hash-consistent wrong artifact for a negative control."""
import hashlib,json,shutil,sys
from pathlib import Path
from PIL import Image
src,dst=map(Path,sys.argv[1:])
shutil.copytree(src,dst)
r=json.loads((dst/"receipt.json").read_text())
def change(name,func):
    p=dst/(name+".png")
    with Image.open(p) as im: a=im.convert("RGBA")
    func(a);a.save(p,compress_level=9)
    r["files"][name]=hashlib.sha256(p.read_bytes()).hexdigest()
cell=r["cell"]
if cell=="resample":
    change("source",lambda x:x.putpixel((0,0),(255,0,0,255)))
    def four(a):
        for y in range(4):
            for x in range(4):a.putpixel((x,y),(255,0,0,255))
    change("after",four)
elif cell=="palette":
    for name in ("before","after"): change(name,lambda x:x.putpixel((0,0),(255,0,255,255)))
elif cell=="relight":
    def recolor(a):
        for y in range(a.height):
            for x in range(a.width):
                r,g,b,al=a.getpixel((x,y))
                if al:a.putpixel((x,y),(255,0,255,al))
    change("after",recolor)
else: raise ValueError(cell)
(dst/"receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
