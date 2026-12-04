#!/bin/bash
# Claude 3 AM, fix pass: re-render S0, S1 (opening continuity) and S6b, S10 (camera rotation wrap). All other frames kept.
cd /workspace/bvs6
exec > run10.log 2>&1
START=$(date +%s)
el() { echo "## T+$(( $(date +%s) - START ))s $*"; }
LIBS="libxrender1 libxfixes3 libxi6 libxkbcommon0 libsm6 libice6 ffmpeg"
apt-get install -y -q $LIBS >/tmp/apt.log 2>&1 || { apt-get update -q >/tmp/apt.log 2>&1; apt-get install -y -q $LIBS >>/tmp/apt.log 2>&1; }
mkdir -p /opt/blender
python3 -c "import tarfile; tarfile.open('/workspace/blender/b.tar.xz').extractall('/opt/blender')"
ln -sf /opt/blender/blender-5.2.5-linux-x64/blender /usr/local/bin/blender
el blender ready
NG=$(nvidia-smi --query-gpu=name --format=csv,noheader | wc -l); echo "## GPUS $NG"
OUT=/workspace/bvs6/out/film2; mkdir -p out/old10
if [ ! -f out/moved10 ]; then
  for i in $(seq 0 93) $(seq 425 484) $(seq 758 787); do f=$OUT/$(printf %04d $i).png; [ -f $f ] && mv $f out/old10/; done
  touch out/moved10
fi
el "kept $(ls $OUT | wc -l) frames"
B="blender -b --factory-startup --python-exit-code 1 --python projects/claude-3am/film.py --"
for k in $(seq 0 $((NG-1))); do
  EXTRA=""; [ $k -gt 0 ] && EXTRA="--keep-seq"
  CUDA_VISIBLE_DEVICES=$k timeout 1200 $B --preset look --device GPU --shots S0,S1,S6b,S10 --mod $k $NG --out $OUT $EXTRA > z$k.log 2>&1 &
  [ $k -eq 0 ] && sleep 40
done
wait
el render done
grep -hE "Traceback|Error|rror:|CAMERA_JUMPS" z*.log | grep -v HIPEW | head -6
N=$(ls $OUT/*.png 2>/dev/null | grep -vc tmp); echo "## FRAMES_RENDERED $N"
ffmpeg -v error -y -framerate 24 -start_number 0 -i $OUT/%04d.png -c:v libx264 -crf 10 -preset medium -pix_fmt yuv420p out/film_3d.mp4 && el encoded
cp run10.log out/run_copy.log
( cd out && tar cf ../result.tar film_3d.mp4 run_copy.log )
curl -sS -m 900 -o /tmp/put.out -w "## UPLOAD_HTTP %{http_code}\n" -X PUT -H "Content-Type: application/octet-stream" --data-binary @result.tar "$(cat upload_url.txt)"
el ALL_DONE
