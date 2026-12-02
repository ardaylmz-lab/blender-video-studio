#!/bin/bash
# Film render job: one Blender per GPU, frames interleaved. Logs to run.log; uploads its own result.
cd /workspace/bvs3
exec > run.log 2>&1
START=$(date +%s)
el() { echo "## T+$(( $(date +%s) - START ))s $*"; }
LIBS="libxrender1 libxfixes3 libxi6 libxkbcommon0 libsm6 libice6 ffmpeg"
apt-get install -y -q $LIBS >/tmp/apt.log 2>&1 || { apt-get update -q >/tmp/apt.log 2>&1; apt-get install -y -q $LIBS >>/tmp/apt.log 2>&1; }
el apt done
mkdir -p /workspace/blender /opt/blender
[ -s /workspace/blender/b.tar.xz ] || curl -sSfL -A 'Mozilla/5.0' -o /workspace/blender/b.tar.xz https://mirror.clarkson.edu/blender/release/Blender5.2/blender-5.2.5-linux-x64.tar.xz
echo '6a93f1316ea794dec3027129fbc05f48b368184be25a8f993dd0301a6020a204  /workspace/blender/b.tar.xz' | sha256sum -c - || echo "## FATAL checksum"
python3 -c "import tarfile; tarfile.open('/workspace/blender/b.tar.xz').extractall('/opt/blender')"
ln -sf /opt/blender/blender-5.2.5-linux-x64/blender /usr/local/bin/blender
blender --version | head -1; el blender ready
NG=$(nvidia-smi --query-gpu=name --format=csv,noheader | wc -l); echo "## GPUS $NG"
OUT=/workspace/bvs3/out/film; mkdir -p $OUT
B="blender -b --factory-startup --python-exit-code 1 --python projects/valid-iterations/film.py --"
for k in $(seq 0 $((NG-1))); do
  EXTRA=""; [ $k -gt 0 ] && EXTRA="--keep-seq"
  CUDA_VISIBLE_DEVICES=$k timeout 5400 $B --preset look --device GPU --mod $k $NG --out $OUT $EXTRA > w$k.log 2>&1 &
  [ $k -eq 0 ] && sleep 25
done
wait
el render done
grep -hE "Traceback|Error|rror:" w*.log | grep -v HIPEW | head -5
N=$(ls $OUT/*.png 2>/dev/null | grep -vc tmp); echo "## FRAMES_RENDERED $N"
grep -h "## FRAME" w*.log | awk '{print $4}' | tr -d s | sort -n | awk '{a[NR]=$1} END{print "## FRAME_TIME min",a[1],"median",a[int(NR/2)],"max",a[NR]}'
ffmpeg -v error -y -framerate 24 -i $OUT/%04d.png -c:v libx264 -crf 8 -preset medium -pix_fmt yuv420p out/film_3d.mp4 && el encoded
cp run.log out/run_copy.log
( cd out && tar cf ../result.tar film_3d.mp4 run_copy.log film/0020.png film/0200.png film/0420.png film/0600.png 2>/dev/null )
ls -la result.tar
curl -sS -m 900 -o /tmp/put.out -w "## UPLOAD_HTTP %{http_code}\n" -X PUT -H "Content-Type: application/octet-stream" --data-binary @result.tar "$(cat upload_url.txt)"
el ALL_DONE
