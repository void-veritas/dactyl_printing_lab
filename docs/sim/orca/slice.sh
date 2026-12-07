#!/bin/zsh
# usage: slice.sh name mesh proc extra-args...
cd ~/claude_projects/dactyl_sim
O=/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer; U=profiles/dd/user/default
n=$1; mesh=$2; proc=$3; shift 3
mkdir -p out/$n
/usr/bin/time -p $O --datadir "$PWD/profiles/dd" --load-settings "$U/machine/X2D sim.json;$U/process/$proc.json" \
  --load-filaments "$U/filament/fil sim.json" --enable-support=1 --support-threshold-angle=45 \
  --brim-type=outer_only --brim-width=5 --enable-arc-fitting=0 --curr-bed-type="Textured PEI Plate" "$@" \
  --debug 3 --logfile out/$n/orca.log --slice 0 --export-statistics --outputdir $PWD/out/$n --export-3mf $n.gcode.3mf work/$mesh.stl > out/$n/cli.log 2>&1
echo "$n exit $?"
