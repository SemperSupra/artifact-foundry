"""Original, synthetic graphics operation probes; no external or private inputs."""
import argparse, hashlib, json, math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, __version__ as pillow_version

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def fixture():
    im=Image.new("RGBA",(64,64),(0,0,0,0))
    d=ImageDraw.Draw(im)
    d.polygon([(8,22),(32,8),(56,22),(56,44),(32,58),(8,44)], fill=(37,52,61,255))
    d.polygon([(8,22),(32,9),(56,22),(32,36)],fill=(94,132,142,255))
    d.polygon([(8,23),(32,37),(32,57),(8,43)],fill=(54,82,94,255))
    d.polygon([(33,37),(55,23),(55,43),(33,56)],fill=(42,64,78,255))
    d.line([(8,22),(32,36),(56,22)],fill=(151,188,183,255),width=1)
    d.polygon([(18,22),(32,14),(46,22),(32,30)],fill=(24,38,47,255))
    d.polygon([(22,22),(32,16),(42,22),(32,28)],fill=(51,207,181,255))
    for j in range(3):
        d.line([(12,29+j*5),(24,36+j*5)], fill=(25,41,49,255),width=2)
        d.line([(41,40+j*4),(51,34+j*4)],fill=(90,132,141,255),width=1)
    return im

def palette(im, colors):
    out=im.copy()
    for y in range(im.height):
        for x in range(im.width):
            r,g,b,a=im.getpixel((x,y))
            if a:
                c=min(colors,key=lambda t:sum((u-v)**2 for u,v in zip((r,g,b),t)))
                out.putpixel((x,y),(*c,a))
    return out

def lum(rgb):
    v=[c/255 for c in rgb[:3]]
    return sum(k*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x,k in zip(v,(.2126,.7152,.0722)))

def contrast(a,b):
    v=sorted([lum(a),lum(b)])
    return (v[1]+.05)/(v[0]+.05)

def run(cell, root):
    root.mkdir(parents=True,exist_ok=False)
    images={}
    metrics={}
    if cell=="resample":
        src=fixture()
        images={"source":src,"before":src.resize((256,256),Image.Resampling.BILINEAR),
                "after":src.resize((256,256),Image.Resampling.NEAREST)}
        metrics["operation"]="nearest-neighbor versus bilinear"
    elif cell=="palette":
        src=Image.new("RGBA",(64,64),(22,28,37,255))
        d=ImageDraw.Draw(src)
        d.rounded_rectangle((7,11,57,52),radius=5,fill=(32,55,67,255),outline=(106,129,136,255),width=1)
        d.rectangle((12,17,51,46),fill=(16,34,41,255))
        d.line([(16,31),(23,31),(27,21),(33,39),(38,27),(48,27)], fill=(49,170,145,255),width=3)
        p=[(20,30,39),(34,55,67),(105,130,135),(32,95,88),(80,230,180)]
        before=palette(src,p)
        # Exact source role is known: no semantic classifier implied.
        after=before.copy()
        for y in range(64):
            for x in range(64):
                if src.getpixel((x,y))[:3]==(49,170,145):
                    after.putpixel((x,y),(80,230,180,255))
        images={"source":src,"before":before,"after":after}
        metrics["operation"]="role-constrained palette"
    elif cell=="relight":
        src=fixture()
        # Separate, editable height proxy; no inference of real material.
        alpha=src.getchannel("A")
        h=Image.new("L",src.size,0)
        hd=ImageDraw.Draw(h)
        hd.polygon([(8,22),(32,8),(56,22),(56,44),(32,58),(8,44)],fill=80)
        hd.polygon([(8,22),(32,8),(56,22),(32,36)],fill=175)
        hd.polygon([(18,22),(32,14),(46,22),(32,30)],fill=120)
        out=src.copy()
        for y in range(1,63):
            for x in range(1,63):
                r,g,b,a=src.getpixel((x,y))
                if not a: continue
                gx=(h.getpixel((x+1,y))-h.getpixel((x-1,y)))/90
                gy=(h.getpixel((x,y+1))-h.getpixel((x,y-1)))/90
                # Fixed light, bounded intensity. No alpha change.
                light=max(.55,min(1.42,1.0+(.30*gx+.42*gy)))
                out.putpixel((x,y),(min(255,round(r*light)),min(255,round(g*light)),min(255,round(b*light)),a))
        images={"source":src,"height":h,"before":src.copy(),"after":out}
        metrics["operation"]="height-derived directional relighting"
    else: raise ValueError(cell)
    for k,i in images.items(): i.save(root/(k+".png"),compress_level=9)
    receipt={"cell":cell,"provider":"Pillow","provider_version":pillow_version,"python":sys.version.split()[0],
             "operation":metrics["operation"],"files":{k:digest(root/(k+".png")) for k in images},
             "grade_issued":False,"native_runtime":"NOT_RUN","human_review":"NOT_RUN"}
    (root/"receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(json.dumps(receipt,sort_keys=True))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cell",choices=["resample","palette","relight"]); p.add_argument("out",type=Path)
    a=p.parse_args(); run(a.cell,a.out)
