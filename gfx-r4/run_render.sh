#!/usr/bin/env bash
set -euo pipefail
: "${GODOT:?exact executable}"
export LIBGL_ALWAYS_SOFTWARE=1 GODOT_SILENCE_ROOT_WARNING=1
root=$(pwd)
cd gfx-r3; python3 generate.py; cp ../gfx-r4/render.gd ./render-r4.gd; cd "$root"
mkdir -p gfx-r4/results
for hz in 60 120; do
  for mode in direct timeline; do
    for rep in a b; do
      p="$root/gfx-r4/results/$hz-$mode-$rep"
      mkdir -p "$p"
      timeout 45s xvfb-run -a -s '-screen 0 640x480x24' "$GODOT" --display-driver x11 --rendering-method gl_compatibility --audio-driver Dummy --path gfx-r3 --fixed-fps "$hz" --script render-r4.gd -- "$hz" "$mode" "$p" > "$p/console.log" 2>&1 || { cat "$p/console.log"; exit 1; }
      cat "$p/console.log"
    done
  done
done
python3 gfx-r4/check_render.py gfx-r4/results > gfx-r4/results/receipt.json
python3 -O gfx-r4/check_render.py gfx-r4/results > gfx-r4/results/receipt-optimized.json
cmp gfx-r4/results/receipt.json gfx-r4/results/receipt-optimized.json
# Alter one byte in actual readback of a positive case. Both interpreter modes must refuse.
p=gfx-r4/results/60-timeline-a/valid.rgba; cp "$p" "$p.bak"
python3 - "$p" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]); b=bytearray(p.read_bytes());b[0]^=255;p.write_bytes(b)
PY
for opt in '' '-O'; do
  if python3 $opt gfx-r4/check_render.py gfx-r4/results > "gfx-r4/results/tamper${opt}.log" 2>&1; then mv "$p.bak" "$p"; echo 'FALSE ACCEPT'; exit 1; fi
done
mv "$p.bak" "$p"
python3 - <<'PY'
import json
from pathlib import Path
r=json.loads(Path('gfx-r4/results/receipt.json').read_text())
for k,v in r.items():
 if k.endswith('-a'):
  for name,row in v.items(): print(k,name,'reasons=',','.join(row['reasons']) or 'PASS','dwell_ticks=',row['dwell_ticks'],'invalid_ticks=',row['invalid_ticks'])
print('GFX09 actual GL framebuffer decisions and repeats passed, optimized parity, tamper refused twice')
PY
sha256sum gfx-r4/results/receipt*.json
