#!/bin/zsh
# usage: cov_halves.sh run  -> strict/loose coverage per half for masks
cd ~/Documents/dactyl_lab/work; P=~/claude_projects/dactyl_sim/venv/bin/python; n=$1
for side in L R; do r=-; [[ $side == R ]] && r=R_p18.txt
 for m in paintLow paintHigh xsup_lipoh zoneLip_all xsup_boss1 zoneBand; do
  echo "$n $side $m $(XSPLIT=130 SIDE=$side $P -I band_cov.py ../repo/experiments/ref-egor/stl/ref_print.stl out/$n/segs.pkl $r $m.npy 2>/dev/null | python3 -c 'import json,sys;d=json.load(sys.stdin);print(d["strict_pct"],d["loose_pct"],"align",d["align_median_mm"],d["strict_by_z"])')" &
 done; done; wait
