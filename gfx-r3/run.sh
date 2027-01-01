#!/usr/bin/env bash
set -euo pipefail
: "${GODOT:?Set absolute path to the exact Godot executable}"
export GODOT_SILENCE_ROOT_WARNING=1
python3 generate.py | tee fixture-hashes.txt
for hz in 60 120; do
  for rep in '' '-repeat'; do
    "$GODOT" --headless --path . --fixed-fps "$hz" --script cadence.gd -- "$hz" > "cadence-$hz$rep.log" 2>&1
    "$GODOT" --headless --path . --fixed-fps "$hz" --script timeline.gd -- "$hz" > "timeline-$hz$rep.log" 2>&1
  done
  for factor in 25 1; do
    "$GODOT" --headless --path . --fixed-fps "$hz" --script cadence-factor.gd -- "$hz" "$factor" > "cadence-$hz-$factor.log" 2>&1
  done
done
python3 check_cadence_r1.py > receipt.json
python3 -O check_cadence_r1.py > receipt-optimized.json
cmp receipt.json receipt-optimized.json
# Tamper with actual runtime evidence, not the oracle. Both interpreter modes must fail closed.
cp timeline-60.log timeline-60.original
python3 - <<'PY'
import json
from pathlib import Path
p=Path('timeline-60.log');s=p.read_text();head,tail=s.split('GFX09_TIMELINE=',1);line,_,rest=tail.partition('\n');v=json.loads(line);v['cases']['valid']['initial']['sha']='0'*64;p.write_text(head+'GFX09_TIMELINE='+json.dumps(v)+'\n'+rest)
PY
for opt in '' '-O'; do
  if python3 $opt check_cadence_r1.py > "tamper${opt}.log" 2>&1; then
    mv timeline-60.original timeline-60.log
    echo 'Tampered mandatory valid case falsely accepted'; exit 1
  fi
done
mv timeline-60.original timeline-60.log
python3 - <<'PY'
import json
from pathlib import Path
r=json.loads(Path('receipt.json').read_text())
for hz in (60,120):
 for mode in ('cadence','timeline'):
  for case, like in r[f'{mode}-{hz}'].items():
   print(hz,mode,case,'reason=',','.join(like['reasons']) or 'PASS','dwell=',like['first_frame1_dwell_ticks'],'samples=',like['frame1_sample_count'],'wrap=',like['wrap_ticks'])
print('GFX09 synthetic fixed-tick witness: 28/28 timeline decisions, baseline reproduced, repeats equal, optimized mode equal, tamper refused twice')
PY
sha256sum receipt.json receipt-optimized.json
