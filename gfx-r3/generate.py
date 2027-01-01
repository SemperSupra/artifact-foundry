"""Original synthetic geometry, stdlib only. Frozen bytes are the prior decoded witness."""
from pathlib import Path
import hashlib

frames=[]
for x,y in [(8,3),(11,4),(12,7),(11,10),(8,11),(5,10),(4,7),(5,4)]:
    p=bytearray(16*16*4)
    for px,py,w,h,col in [(7,13,3,2,(255,255,255,255)),(x,y,2,2,(40,180,220,255))]:
        for j in range(py,py+h):
            for i in range(px,px+w):
                k=(j*16+i)*4
                p[k:k+4]=bytes(col)
    frames.append(bytes(p))
shift=frames.copy()
f=frames[3]
shift[3]=b''.join(f[j*64+60:j*64+64]+f[j*64:j*64+60] for j in range(16))
swap=frames.copy();swap[1],swap[2]=swap[2],swap[1]
valid='8dfe0db79de0826dc0a017bb84d686be5fbc9489ffbee775851dc28dd792d4d9'
for name,fs,expected in [
    ('valid',frames,valid),('flat',frames,valid),('wrong_loop',frames,valid),
    ('missing',frames[:3]+frames[4:],'fa662b67b9e1a6c024b81c40af01bc37936016f74061c3a461878b1cf4d668d4'),
    ('swap',swap,'4a366bcf03f24013f0d973a969fc430a23c2e81075e85c49fb594cfd4be8f4f6'),
    ('shift',shift,'3598479c6ed4000f704a6b462787ea1d1b39a427102fe3232614209241ba488b')]:
    b=b''.join(fs)
    actual=hashlib.sha256(b).hexdigest()
    if actual!=expected: raise RuntimeError((name,actual,expected))
    Path(name+'.rgba').write_bytes(b)
    print(name,actual,len(b))
