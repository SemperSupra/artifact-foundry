"""Read-only fixture contract: pin inputs separately; verify actual operation."""
import hashlib,json,sys
from pathlib import Path
from PIL import Image
from verify import require,verify

# Separately frozen fixture-source and baseline identities from R0 run, not the
# candidate receipt. Narrow fixture contract, not an authenticated trust store.
PINS={
 "resample":{"source":"6c03e6455c15f9cfbdba9bf221916ed1ac807203f1212fff6519a37aa34a0ead",
             "before":"50b971ba136312a28127e14e489b773898a2a29775a7746bb3de7b7fa7383694"},
 "palette":{"source":"cb90b8daa1dfa5e00a09cc938d3cced0b64885d28e5c4a38315e0056f96484ac",
            "before":"a7f0692e9144033b9c753ada3657c848793472d5683c1f0898459781faf2bfea"},
 "relight":{"source":"6c03e6455c15f9cfbdba9bf221916ed1ac807203f1212fff6519a37aa34a0ead",
            "before":"6c03e6455c15f9cfbdba9bf221916ed1ac807203f1212fff6519a37aa34a0ead",
            "height":"b8d6ad9b36480645a73ccf2d09288ba2b0f1040feb2131c15140a2b4e3da27bd"}
}
def main(root):
    r=json.loads((root/"receipt.json").read_text());cell=r["cell"]
    require(cell in PINS,"unknown cell")
    for n,h in PINS[cell].items():
        require(hashlib.sha256((root/(n+".png")).read_bytes()).hexdigest()==h,"trusted fixture mismatch: "+n)
    verify(root)
    if cell=="relight":
        with Image.open(root/"source.png") as x: s=x.convert("RGBA")
        with Image.open(root/"after.png") as x: a=x.convert("RGBA")
        with Image.open(root/"height.png") as x: h=x.convert("L")
        # Independent pixel equation, with explicit border/transparent handling.
        for y in range(64):
            for x in range(64):
                p=s.getpixel((x,y));expected=p
                if 0<x<63 and 0<y<63 and p[3]:
                    dx=h.getpixel((x+1,y))-h.getpixel((x-1,y))
                    dy=h.getpixel((x,y+1))-h.getpixel((x,y-1))
                    k=min(1.42,max(.55,1+dx/300+7*dy/1500))
                    expected=tuple(min(255,round(v*k)) for v in p[:3])+(p[3],)
                require(a.getpixel((x,y))==expected,"directional light equation mismatch")
    print(json.dumps({"cell":cell,"status":"PINNED_FIXTURE_NUMERIC_PASS","grade_issued":False}))
if __name__=="__main__":main(Path(sys.argv[1]))
