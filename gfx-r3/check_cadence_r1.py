"""Fixed original intent (not generator or engine's own schedule). Uses runtime signal AND samples."""
import json, hashlib, math, sys
from pathlib import Path
positions=[(8,3),(11,4),(12,7),(11,10),(8,11),(5,10),(4,7),(5,4)]
def pixel_hash(x,y):
 b=bytes(v for j in range(16) for i in range(16) for v in ((255,255,255,255) if 7<=i<=9 and 13<=j<=14 else (40,180,220,255) if x<=i<=x+1 and y<=j<=y+1 else (0,0,0,0)))
 return hashlib.sha256(b).hexdigest()
pins=[pixel_hash(*p) for p in positions]
def load(path):
 s=path.read_text()
 return json.loads(s.split('GFX09_TIMELINE=' if 'GFX09_TIMELINE=' in s else 'GFX09_RESULT=',1)[1].splitlines()[0])['cases']
def measure(v,name,hz):
 times=[5,115,40,40,120,40,40,40] if name=='short_long' else [80,40,40,40,120,40,40,40]
 ideal=[]; t=0
 for loop in range(3):
  for i,ms in enumerate(times):
   t+=ms
   if t<=1000:ideal.append((t*hz/1000,(i+1)%8))
 ev=v['events']; obs=[v['initial']]+ev
 # one-tick allowance for event observation and fixed-frame sampling; final boundary may be unobserved.
 required=sum(t<hz-1 for t,_ in ideal)
 count_ok=required<=len(ev)<=len(ideal)
 paired=list(zip(ev,ideal))
 frame_ok=count_ok and all(e['frame']==f for e,(_,f) in paired)
 pixel_ok=v['initial']['sha']==pins[0] and frame_ok and all(e['sha']==pins[f] for e,(_,f) in paired)
 anchor_ok=all(e['anchor'] for e in obs+v['samples'])
 sample_identity_ok=all(0<=e["frame"]<8 and e["sha"]==pins[e["frame"]] for e in v["samples"])
 time_ok=count_ok and all(abs(e['tick']-t)<=1.000001 for e,(t,_) in paired)
 f1=next((x['tick'] for x in ev if x['frame']==1),None);f2=next((x['tick'] for x in ev if x['frame']==2),None)
 long_ok=True if name!='short_long' else f1 is not None and f2 is not None and (f2-f1)>=math.floor(115*hz/1000)-1
 reasons=[label for ok,label in [(frame_ok,"ORDER_OR_COUNT"),(pixel_ok,"PIXELS_OR_ORDER"),(anchor_ok,"ANCHOR"),(sample_identity_ok,"SAMPLED_FRAME_IDENTITY"),(time_ok,"TIMING"),(v['playing_after'],"LOOP_MODE"),(long_ok,"LONG_FRAME_DWELL")] if not ok]
 return {"reasons":reasons,"wrap_ticks":[e['tick'] for e in ev if e['frame']==0],"first_frame1_dwell_ticks":None if f1 is None or f2 is None else f2-f1,"frame1_sample_count":sum(x['frame']==1 for x in v['samples']),"max_abs_tick_error":round(max((abs(e['tick']-t) for e,(t,_) in paired),default=0),4),"runtime_delta_s":v['delta_s']}
out={}
for hz in (60,120):
 for stem in (f'cadence-{hz}',f'cadence-{hz}-repeat',f'cadence-{hz}-25',f'cadence-{hz}-1',f'timeline-{hz}',f'timeline-{hz}-repeat'):
  f=Path(stem+'.log')
  if not f.exists():continue
  out[stem]={k:measure(v,k,hz) for k,v in load(f).items()}
for hz in (60,120):
 for k in ('valid','short_long'):
  if out[f'timeline-{hz}'][k]['reasons']: raise RuntimeError((hz,k,out[f'timeline-{hz}'][k]))
  if "TIMING" not in out[f'cadence-{hz}'][k]['reasons']: raise RuntimeError((hz,k,"missed baseline timing failure"))
 for k in ('flat','swap','shift','missing','wrong_loop'):
  if not out[f'timeline-{hz}'][k]['reasons']: raise RuntimeError((hz,k,"negative accepted"))
 for stem in (f"cadence-{hz}",f"timeline-{hz}"):
  if out[stem]!=out[stem+"-repeat"]: raise RuntimeError((stem,"repeat mismatch"))
print(json.dumps(out,indent=2,sort_keys=True))
