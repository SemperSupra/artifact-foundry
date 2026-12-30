"""Independent readback: no imports from producing trial; explicit failure in -O."""
import hashlib, json, sys
from pathlib import Path
from PIL import Image
def require(cond,why):
    if not cond: raise ValueError(why)
def contrast(c,d):
    def Y(p):
        return sum(w*(v/3294.6 if v<=10 else ((v/255+0.055)/1.055)**2.4) for w,v in zip((0.2126,0.7152,0.0722),p))
    a,b=sorted((Y(c),Y(d)));return (b+.05)/(a+.05)
def verify(root):
    r=json.loads((root/"receipt.json").read_text())
    cell=r["cell"]; names={"source","before","after"} | ({"height"} if cell=="relight" else set())
    require(set(r["files"])==names,"unexpected media membership")
    require(r["grade_issued"] is False and r["native_runtime"]=="NOT_RUN" and r["human_review"]=="NOT_RUN","false grade")
    for n,h in r["files"].items(): require(hashlib.sha256((root/(n+".png")).read_bytes()).hexdigest()==h,"byte mismatch "+n)
    s,b,a=[Image.open(root/(n+".png")).convert("RGBA") for n in ("source","before","after")]
    m={}
    if cell=="resample":
        require(a.size==b.size==(256,256) and s.size==(64,64),"size")
        wrong=sum(a.getpixel((x,y))!=s.getpixel((x//4,y//4)) for y in range(256) for x in range(256))
        blurred=sum(b.getpixel((x,y))!=s.getpixel((x//4,y//4)) for y in range(256) for x in range(256))
        require(wrong==0 and blurred>0,"pixel-block falsifier")
        m={"nearest_block_errors":wrong,"bilinear_block_errors":blurred}
    elif cell=="palette":
        mask=[i for i,p in enumerate(s.getdata()) if p[:3]==(49,170,145)]
        sb,bb,ab=list(s.getdata()),list(b.getdata()),list(a.getdata())
        require(mask and all(ab[i][:3]==(80,230,180) for i in mask),"missing signal role")
        require(all(ab[i]==bb[i] for i in range(len(sb)) if i not in set(mask)),"changed non-role")
        bc=contrast(bb[mask[0]],bb[18*64+13]);ac=contrast(ab[mask[0]],ab[18*64+13])
        require(ac>bc and ac>=4.5 and bc<4.5,"contrast falsifier")
        m={"role_pixels":len(mask),"before_contrast":round(bc,4),"after_contrast":round(ac,4)}
    elif cell=="relight":
        require(s.size==a.size==b.size and s.tobytes()==b.tobytes(),"baseline drift")
        require(s.getchannel("A").tobytes()==a.getchannel("A").tobytes(),"alpha drift")
        changed=sum(p!=q for p,q in zip(s.getdata(),a.getdata()))
        require(changed>0,"no effect")
        m={"changed_pixels":changed,"alpha_differences":0}
    else: raise ValueError("unknown cell")
    print(json.dumps({"cell":cell,"status":"NUMERIC_CONTROL_PASS","measurements":m,"grade_issued":False},sort_keys=True))
if __name__=="__main__": verify(Path(sys.argv[1]))
