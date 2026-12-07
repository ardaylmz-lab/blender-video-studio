#!/bin/bash
# Being Made: beauty frames on all GPUs, then the clay and wire passes; encodes near-lossless mp4s and uploads them.
cd /workspace/bvs11
exec > run11.log 2>&1
START=$(date +%s)
el() { echo "## T+$(( $(date +%s) - START ))s $*"; }
LIBS="libxrender1 libxfixes3 libxi6 libxkbcommon0 libsm6 libice6 ffmpeg"
apt-get install -y -q $LIBS >/tmp/apt.log 2>&1 || { apt-get update -q >/tmp/apt.log 2>&1; apt-get install -y -q $LIBS >>/tmp/apt.log 2>&1; }
mkdir -p /opt/blender
python3 -c "import tarfile; tarfile.open('/workspace/blender/b.tar.xz').extractall('/opt/blender')"
ln -sf /opt/blender/blender-5.2.5-linux-x64/blender /usr/local/bin/blender
el blender ready
NG=$(nvidia-smi --query-gpu=name --format=csv,noheader | wc -l); echo "## GPUS $NG"
B="blender -b --factory-startup --python-exit-code 1 --python projects/claude-made/film.py --"
mkdir -p out/beauty out/clay out/wire
for k in $(seq 0 $((NG-1))); do
  CUDA_VISIBLE_DEVICES=$k timeout 2700 $B --preset look --device GPU --mod $k $NG --out out/beauty > w$k.log 2>&1 &
done
wait
el beauty done
CUDA_VISIBLE_DEVICES=0 timeout 900 $B --preset look --device GPU --pass clay --out out/clay > c.log 2>&1 &
CUDA_VISIBLE_DEVICES=1 timeout 900 $B --preset look --device GPU --pass wire --out out/wire > x.log 2>&1 &
wait
el passes done
grep -hE "Traceback|Error|rror:|CAMERA_JUMPS" w*.log c.log x.log | grep -v HIPEW | sort | uniq | head -8
echo "## FRAMES beauty $(ls out/beauty/*.png | grep -vc tmp) clay $(ls out/clay | wc -l) wire $(ls out/wire | wc -l)"
grep -h "## FRAME " w*.log | awk '{print $4}' | tr -d s | sort -n | awk '{a[NR]=$1} END{print "## FRAME_TIME min",a[1],"median",a[int(NR/2)],"max",a[NR]}'
ffmpeg -v error -y -framerate 24 -start_number 0 -i out/beauty/%04d.png -c:v libx264 -crf 8 -preset medium -pix_fmt yuv444p out/beauty.mp4
C0=$(ls out/clay | head -1 | cut -c1-4); W0=$(ls out/wire | head -1 | cut -c1-4)
ffmpeg -v error -y -framerate 24 -start_number $((10#$C0)) -i out/clay/%04d.png -c:v libx264 -crf 8 -pix_fmt yuv444p out/clay.mp4
ffmpeg -v error -y -framerate 24 -start_number $((10#$W0)) -i out/wire/%04d.png -c:v libx264 -crf 8 -pix_fmt yuv444p out/wire.mp4
el encoded
cp run11.log out/run_copy.log
( cd out && tar cf ../result.tar beauty.mp4 clay.mp4 wire.mp4 run_copy.log )
ls -la result.tar
curl -sS -m 900 -o /tmp/put.out -w "## UPLOAD_HTTP %{http_code}\n" -X PUT -H "Content-Type: application/octet-stream" --data-binary @result.tar "$(cat upload_url.txt)"
el ALL_DONE
