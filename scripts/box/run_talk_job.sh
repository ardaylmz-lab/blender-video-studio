#!/bin/bash
# Self-contained render job for the Higgsfield box. Everything logs to run.log; results upload themselves.
cd /workspace/bvs2
exec > run.log 2>&1
START=$(date +%s)
el() { echo "## T+$(( $(date +%s) - START ))s $*"; }
LIBS="libxrender1 libxfixes3 libxi6 libxkbcommon0 libsm6 libice6 ffmpeg"
apt-get install -y -q $LIBS >/tmp/apt.log 2>&1 || { apt-get update -q >/tmp/apt.log 2>&1; apt-get install -y -q $LIBS >>/tmp/apt.log 2>&1; }
el apt done; tail -1 /tmp/apt.log
mkdir -p /workspace/blender /opt/blender
if [ ! -s /workspace/blender/b.tar.xz ]; then
  curl -sSfL -A 'Mozilla/5.0' -o /workspace/blender/b.tar.xz https://mirror.clarkson.edu/blender/release/Blender5.2/blender-5.2.5-linux-x64.tar.xz
fi
echo '6a93f1316ea794dec3027129fbc05f48b368184be25a8f993dd0301a6020a204  /workspace/blender/b.tar.xz' | sha256sum -c - || { echo "## FATAL checksum"; }
python3 -c "import tarfile; tarfile.open('/workspace/blender/b.tar.xz').extractall('/opt/blender')"
ln -sf /opt/blender/blender-5.2.5-linux-x64/blender /usr/local/bin/blender
blender --version | head -1; el blender ready
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
P=projects/valid-iterations
B="blender -b --factory-startup --python-exit-code 1 --python $P/scene.py --"
mkdir -p out
timeout 420 $B --shot hero --anim talk --preset final --device GPU --fs 45 --fe 46 --out /workspace/bvs2/out/probe 2>&1 | grep -E "^##|Error|Traceback|rror"
el probe done
T=$(grep "## FRAME 46" run.log | awk '{print $4}' | tr -d s | cut -d. -f1)
PRESET=look
if [ -n "$T" ] && [ "$T" -le 11 ]; then PRESET=final; fi
echo "## PRESET $PRESET (final frame 46 took ${T}s)"
timeout 1320 $B --shot hero --anim talk --preset $PRESET --device GPU --out /workspace/bvs2/out/talk 2>&1 | grep -E "^##|Error|Traceback|rror"
el render done; N=$(ls out/talk/*.png 2>/dev/null | wc -l); echo "## FRAMES_RENDERED $N"
ffmpeg -v error -y -framerate 24 -pattern_type glob -i 'out/talk/*.png' -c:v libx264 -crf 12 -preset slow -pix_fmt yuv420p out/talk.mp4 && el encoded
cp run.log out/run_copy.log; [ -f /workspace/bvs/out/test.log ] && cp /workspace/bvs/out/test.log out/prev_test.log
( cd out && tar cf ../result.tar talk.mp4 run_copy.log $(ls prev_test.log 2>/dev/null) probe/0046.png talk/0001.png talk/0030.png talk/0060.png talk/0095.png 2>/dev/null )
ls -la result.tar
curl -sS -m 600 -o /tmp/put.out -w "## UPLOAD_HTTP %{http_code}\n" -X PUT -H "Content-Type: application/octet-stream" --data-binary @result.tar "$(cat upload_url.txt)"
el ALL_DONE
