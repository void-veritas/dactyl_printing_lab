#!/bin/zsh
# Exp-001 plate: A35, A45, B55, B65 on one plate. Writes exp001_thumb_piece.3mf (project) and .gcode.3mf (sliced).
cd ~/claude_projects/dactyl_sim
O=/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer; U=profiles/dd/user/default; B=exp001_thumb_piece
ARGS=(--datadir "$PWD/profiles/dd" --load-settings "$U/machine/Bambu Lab X2D 0.4 nozzle - exp001.json;$U/process/0.16mm Standard @BBL X2D - exp001.json" --load-filaments "$U/filament/Bambu ABS-GF @BBL X2D - exp001.json" --wall-loops=4 --enable-support=1 --support-type="tree(auto)" --support-threshold-angle=45 --brim-type=outer_only --brim-width=5 --curr-bed-type="Textured PEI Plate" --arrange 1 --orient 0)
M=(exp001/A35.stl exp001/A45.stl exp001/B55.stl exp001/B65.stl)
$O $ARGS --outputdir "$PWD/exp001" --export-3mf $B.3mf $M > exp001/project.log 2>&1; echo "project exit $?"
$O $ARGS --slice 0 --export-statistics --outputdir "$PWD/exp001/out" --export-3mf $B.gcode.3mf $M > exp001/slice.log 2>&1; echo "slice exit $?"; sort exp001/slice.log | uniq -c
mv exp001/out/$B.gcode.3mf exp001/
for n in A35 A45 B55 B65; do $O $ARGS --slice 0 --export-statistics --outputdir "$PWD/exp001/solo_$n" exp001/$n.stl > exp001/solo_$n.log 2>&1; echo "solo $n exit $?"; done
