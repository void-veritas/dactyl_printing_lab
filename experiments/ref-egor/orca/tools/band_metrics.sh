#!/bin/zsh
# usage: band_metrics.sh name rotfile|-
cd ~/Documents/dactyl_lab/work; P=~/claude_projects/dactyl_sim/venv/bin/python; n=$1; r=$2; g=$(ls out/$n/plate_*.gcode)
[ -f out/$n/segs.pkl ] || $P -I gparse.py $g out/$n/segs.pkl >/dev/null
$P -I band_cov.py ../repo/experiments/ref-egor/stl/ref_print.stl out/$n/segs.pkl $r zoneBand.npy out/$n/bandpts.npy > out/$n/band.json
off=$(python3 -c "import json;print(json.load(open('out/$n/band.json'))['offset_xy'])")
$P -I band_speed.py $g out/$n/bandpts.npy "$off" > out/$n/band_speed.json
python3 - $n <<'P'
import json,sys,glob,statistics
n=sys.argv[1]; b=json.load(open(f'out/{n}/band.json')); sp=json.load(open(f'out/{n}/band_speed.json'))
s=json.load(open(glob.glob(f'out/{n}/plate_*.statistics.json')[0])); S=s['summary']; f=S['filaments'][0]
z0,z1=b['band_z']; lt=[L['time'] for L in s['layers'] if z0<=L['z']<=z1]
r=dict(name=n,time=f"{int(round(S['time']/60))//60} ч {int(round(S['time']/60))%60:02d} мин",total_g=round(f['weight'],1),model_g=round(f['model']['weight'],1),support_g=round(f['support']['weight'],1),
 band_strict=b['strict_pct'],band_loose=b['loose_pct'],band_z=b['band_z'],align=b['align_median_mm'],band_le25_pct=sp['speed_share_pct']['<=25'],band_speed=sp['speed_share_pct'],
 band_layer_time_median_s=round(statistics.median(lt),1) if lt else None,band_layers=len(lt))
json.dump(r,open(f'out/{n}/metrics.json','w')); print(json.dumps(r,ensure_ascii=False))
P
