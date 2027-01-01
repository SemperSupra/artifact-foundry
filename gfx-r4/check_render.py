"""Independent readback: interpret raw actual framebuffer RGBA, compare against ideal predeclared schedule."""
import hashlib,json,math,sys
from pathlib import Path
positions=[(8,3),(11,4),(12,7),(11,10),(8,11),(5,10),(4,7),(5,4)]
# Actual GL target is composited on black; transparent pixels become opaque black.
def frame(x,y):
 return bytes(v for j in range(16) for i in range(16) for v in ((255,255,255,255) if 7<=i<=9 and 13<=j<=14 else (40,180,220,255) if x<=i<=x+1 and y<=j<=y+1 else (0,0,0,255)))
frames=[frame(*pos) for pos in positions]
# Expected RGB identities; validate alpha separately to account for opaque viewport readback.
expected={bytes(c for i,c in enumerate(f) if i%4!=3):n for n,f in enumerate(frames)}
def ideal(ms,t):
 t=t%sum(ms)
 for i,d in enumerate(ms):
  if t<d: return i
  t-=d
 raise RuntimeError('schedule')
def classify(path,hz,name,metadata):
 b=path.read_bytes(); n=hz+1
 if len(b)!=n*1024: raise RuntimeError(('INCOMPLETE_FRAMEBUFFER',str(path),len(b)))
 ids=[]
 for off in range(0,len(b),1024):
  f=b[off:off+1024]; rgb=bytes(c for i,c in enumerate(f) if i%4!=3)
  ids.append(expected.get(rgb,-1))
 times=[5,115,40,40,120,40,40,40] if name=='short_long' else [80,40,40,40,120,40,40,40]
 # One tick allowance for observation relative to start/quantization. A 5 ms image need not appear on every wrap.
 errors=[]
 for tick,actual in enumerate(ids):
  t=tick*1000/hz; lo=max(0,t-1000/hz); hi=t+1000/hz
  allowed={ideal(times,timeslot*.25) for timeslot in range(math.floor(lo*4),math.ceil(hi*4)+1)} if tick else {0}
  if actual not in allowed:errors.append(tick)
 first=next((i for i,v in enumerate(ids) if v==1),None)
 dwell=0
 if first is not None:
  for v in ids[first:]:
   if v!=1: break
   dwell+=1
 reasons=[]
 if -1 in ids:reasons.append('FRAMEBUFFER_PIXELS_OR_ANCHOR')
 if errors:reasons.append('DISPLAY_TIMING_OR_ORDER')
 if not metadata['playing_after']:reasons.append('LOOP_MODE')
 if name=='short_long' and dwell<math.floor(115*hz/1000)-1:reasons.append('LONG_FRAME_DWELL')
 if len(metadata['samples'])!=n or [x['tick'] for x in metadata['samples']]!=list(range(n)):raise RuntimeError('sample provenance')
 if abs(metadata['delta_s']-1/hz)>1e-6:raise RuntimeError('wrong process delta')
 return {'reasons':reasons,'first_invalid_tick':errors[0] if errors else None,'invalid_ticks':len(errors),'dwell_ticks':dwell,'ids':ids,'sha256':hashlib.sha256(b).hexdigest()}
root=Path(sys.argv[1]); report={}
for hz in (60,120):
 for mode in ('direct','timeline'):
  for rep in ('a','b'):
   p=root/f'{hz}-{mode}-{rep}'; meta=json.loads((p/'engine.json').read_text())
   if meta['renderer']!='gl_compatibility' or not meta['device'] or 'dummy' in meta['device'].lower():raise RuntimeError('NOT_ACTUAL_GL')
   required={'valid','short_long'} if mode=='direct' else {'valid','short_long','flat','swap','shift','missing','wrong_loop'}
   if set(meta['cases'])!=required:raise RuntimeError('CASE_SET')
   report[p.name]={k:classify(p/(k+'.rgba'),hz,k,v) for k,v in meta['cases'].items()}
  if report[f'{hz}-{mode}-a']!=report[f'{hz}-{mode}-b']:raise RuntimeError(('REPEAT_MISMATCH',hz,mode))
  if mode=='direct':
   if not report[f'{hz}-{mode}-a']['short_long']['reasons']:raise RuntimeError(('BASELINE_NOT_REPRODUCED',hz))
  else:
   for name,v in report[f'{hz}-{mode}-a'].items():
    positive=name in ('valid','short_long')
    if positive==bool(v['reasons']):raise RuntimeError(('UNEXPECTED_DECISION',hz,name,v))
print(json.dumps(report,indent=2,sort_keys=True))
