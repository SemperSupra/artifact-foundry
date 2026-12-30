from pathlib import Path
import sys
from PIL import Image,ImageDraw
out=Path(sys.argv[1]);out.mkdir()
a=Image.new("RGB",(32,32),(20,151,154));d=ImageDraw.Draw(a);d.rectangle((5,5,26,26),outline=(120,230,210),width=2)
b=Image.new("RGB",(32,32),(190,86,35));d=ImageDraw.Draw(b);d.ellipse((6,6,25,25),outline=(255,190,92),width=2)
before=Image.new("RGB",(64,32));before.paste(a,(0,0));before.paste(b,(32,0))
after=Image.new("RGB",(72,36))
for i,t in enumerate([a,b]):
 for y in range(36):
  for x in range(36):after.putpixel((i*36+x,y),t.getpixel((min(31,max(0,x-2)),min(31,max(0,y-2)))))
for n,t in [("tile-a",a),("tile-b",b),("before",before),("after",after)]:t.save(out/(n+".png"))
