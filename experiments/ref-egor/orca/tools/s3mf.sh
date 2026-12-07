#!/bin/zsh
# usage: s3mf.sh name extra-args...   (slices plate 19 of the user's 3mf with its embedded settings)
cd ~/Documents/dactyl_lab/work
O=/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer
n=$1; shift
mkdir -p out/$n
/usr/bin/time -p $O --datadir "$PWD/dd" --allow-newer-file --arrange 0 --orient 0 --enable-arc-fitting=0 --curr-bed-type="Textured PEI Plate" "$@" \
  --debug 3 --logfile out/$n/orca.log --slice 19 --export-statistics --outputdir $PWD/out/$n \
  "${F3MF:-$PWD/../Cygnus+Case+for+weekin+2.4g.3mf}" > out/$n/cli.log 2>&1
echo "$n exit $?"
