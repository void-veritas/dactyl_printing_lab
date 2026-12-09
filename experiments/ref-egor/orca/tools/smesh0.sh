#!/bin/zsh
# usage: smesh.sh name printer(a1|x2d) mesh.stl extra-args...
cd ~/Documents/dactyl_lab/work
O=/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer; U=dd/user/default
n=$1; pr=$2; mesh=$3; shift 3
if [[ $pr == a1 ]]; then S="$U/machine/A1M sim.json;$U/process/A1M proc ref.json"; F="$U/filament/A1M PLA Matte sim.json"; X=(--machine-max-acceleration-x=20000,20000 --machine-max-acceleration-y=20000,20000 --machine-max-acceleration-travel=9000,9000)
else S="$U/machine/X2D sim.json;$U/process/X2D proc ref.json"; F="$U/filament/fil sim.json"; X=(); fi
mkdir -p out/$n
/usr/bin/time -p $O --datadir "$PWD/dd" --load-settings "$S" --load-filaments "$F" \
  --arrange 0 --orient 0 $X --enable-arc-fitting=0 --curr-bed-type="Textured PEI Plate" "$@" \
  --debug 3 --logfile out/$n/orca.log --slice 0 --export-statistics --outputdir $PWD/out/$n "$mesh" > out/$n/cli.log 2>&1
echo "$n exit $?"
