#!/usr/bin/env python3
"""Synthetic nonmusical test signal; not soundtrack or game-audio production."""
import hashlib
import json
import math
import random
import struct
N=128
OFFSET=64
TOTAL=384
# Predeclared signal test: absolute level, signed correlation and event timing.
MIN_RMS=50
MIN_CORR=.95

def burst(seed):
    r=random.Random(seed)
    return [int(r.choice((-1,1))*2000*(N-i)/N) for i in range(N)]
ref=burst(42)
other=burst(24)
def embed(x,offset=OFFSET):
    a=[0]*TOTAL
    a[offset:offset+len(x)]=x
    return a
def assess(samples):
    actual=samples[OFFSET:OFFSET+N]
    rms=math.sqrt(sum(x*x for x in actual)/N)
    dot=sum(x*y for x,y in zip(actual,ref))
    norms=math.sqrt(sum(x*x for x in actual)*sum(y*y for y in ref))
    corr=dot/norms if norms else 0
    return rms,corr,rms>=MIN_RMS and corr>=MIN_CORR
cases={
    "present":(embed(ref),True),
    "scaled_benign":(embed([x//2 for x in ref]),True),
    "wrong_cue":(embed(other),False),
    "muted":([0]*TOTAL,False),
    "late":(embed(ref,OFFSET+N),False),
    "near_silent":(embed([x//50 for x in ref]),False),
}
out=[]
for k,(samples,expected) in cases.items():
    # Text prior intentionally unchanged on every case.
    metadata="EXPECTED_EVENT_CORRECT_CUE"
    rms,corr,actual=assess(samples)
    if actual != expected:
        raise SystemExit(f"UNEXPECTED {k}: {actual}, expected {expected}")
    out.append({"case":k,"metadata":metadata,"pcm_sha256":hashlib.sha256(struct.pack("<"+"h"*len(samples),*samples)).hexdigest(),"event_rms":round(rms,5),"signed_correlation":round(corr,6),"accept":actual})
print(json.dumps({"disposition":"SYNTHETIC_ORACLE_ONLY","controls":out,"all_expected":True},sort_keys=True,indent=2))
