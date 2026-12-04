#!/bin/bash
# Claude 3 AM spec ad: full film, one Blender per GPU, frames interleaved. Uploads its own result.
cd /workspace/bvs6
exec > run8.log 2>&1
START=$(date +%s)
el() { echo "## T+$(( $(date +%s) - START ))s $*"; }
LIBS="libxrender1 libxfixes3 libxi6 libxkbcommon0 libsm6 libice6 ffmpeg"
apt-get install -y -q $LIBS >/tmp/apt.log 2>&1 || { apt-get update -q >/tmp/apt.log 2>&1; apt-get install -y -q $LIBS >>/tmp/apt.log 2>&1; }
el apt done
mkdir -p /opt/blender
python3 -c "import tarfile; tarfile.open('/workspace/blender/b.tar.xz').extractall('/opt/blender')"
ln -sf /opt/blender/blender-5.2.5-linux-x64/blender /usr/local/bin/blender
blender --version | head -1; el blender ready
NG=$(nvidia-smi --query-gpu=name --format=csv,noheader | wc -l); echo "## GPUS $NG"
OUT=/workspace/bvs6/out/film2; mkdir -p $OUT
B="blender -b --factory-startup --python-exit-code 1 --python projects/claude-3am/film.py --"
for k in $(seq 0 $((NG-1))); do
  EXTRA=""; [ $k -gt 0 ] && EXTRA="--keep-seq"
  CUDA_VISIBLE_DEVICES=$k timeout 3000 $B --preset look --device GPU --mod $k $NG --out $OUT $EXTRA > x$k.log 2>&1 &
  [ $k -eq 0 ] && sleep 40
done
wait
el render done
grep -hE "Traceback|Error|rror:" x*.log | grep -v HIPEW | head -5
N=$(ls $OUT/*.png 2>/dev/null | grep -vc tmp); echo "## FRAMES_RENDERED $N"
grep -h "## FRAME" x*.log | awk '{print $4}' | tr -d s | sort -n | awk '{a[NR]=$1} END{print "## FRAME_TIME min",a[1],"median",a[int(NR/2)],"max",a[NR]}'
ffmpeg -v error -y -framerate 24 -start_number 0 -i $OUT/%04d.png -c:v libx264 -crf 10 -preset medium -pix_fmt yuv420p out/film_3d.mp4 && el encoded
cp run8.log out/run_copy.log
( cd out && tar cf ../result.tar film_3d.mp4 run_copy.log )
ls -la result.tar
curl -sS -m 900 -o /tmp/put.out -w "## UPLOAD_HTTP %{http_code}\n" -X PUT -H "Content-Type: application/octet-stream" --data-binary @result.tar "$(cat upload_url.txt)"
el ALL_DONE
