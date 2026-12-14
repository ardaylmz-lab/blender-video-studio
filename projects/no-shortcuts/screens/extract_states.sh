#!/bin/bash
# The monitor in "No Shortcuts" plays our earlier film. Its frames (states/bm0000.png ...) are not in git; rebuild them here.
cd "$(dirname "$0")" && mkdir -p states
ffmpeg -v error -y -i monitor_source.mp4 -vf scale=960:540 -frames:v 701 -start_number 0 states/bm%04d.png
echo "states: $(ls states | grep -c '^bm')"
