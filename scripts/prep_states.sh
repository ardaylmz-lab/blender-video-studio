#!/bin/bash
# Render every screen state a film needs: scripts/prep_states.sh <project_dir> <page.html> [scale]
set -e
P=$1; PAGE=$2; SC=${3:-4}
blender -b --factory-startup --python-exit-code 1 --python $P/film.py -- --out /dev/null --dump $P/timeline.json | grep "##"
STATES=$(python3 -c "import json;print(' '.join(json.load(open('$P/timeline.json'))['states']))")
mkdir -p $P/screens/states
NEED=""; for s in $STATES; do [ -s $P/screens/states/$s.png ] || NEED="$NEED $s"; done
[ -z "$NEED" ] || SCALE=$SC node scripts/render_states.js $PAGE $P/screens/states 1600 900 $NEED
echo "states: $(echo $STATES | wc -w) needed, $(ls $P/screens/states | wc -l) on disk"
