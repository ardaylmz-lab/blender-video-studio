#!/bin/bash
# Template (used for No Shortcuts v3): vertical then horizontal. Each: check, render on every GPU, encode, upload.
# Ship it in a bundle with base.tar (film.py, script.json, audio/lines, art, studio) and upload_v.txt / upload_h.txt holding
# presigned PUT URLs minted right before the job. Start: (nohup ./run_two_aspects_job.sh >/dev/null 2>&1 &)
cd /workspace/bvs12
exec > run16.log 2>&1
START=$(date +%s); el() { echo "## T+$(( $(date +%s) - START ))s $*"; }
tar xf base.tar && el base applied
LIBS="libxrender1 libxfixes3 libxi6 libxkbcommon0 libsm6 libice6 ffmpeg"
apt-get install -y -q $LIBS >/tmp/apt.log 2>&1 || { apt-get update -q >/tmp/apt.log 2>&1; apt-get install -y -q $LIBS >>/tmp/apt.log 2>&1; }
mkdir -p /opt/blender
[ -x /opt/blender/blender-5.2.5-linux-x64/blender ] || python3 -c "import tarfile; tarfile.open('/workspace/blender/b.tar.xz').extractall('/opt/blender')"
el ready
B="/opt/blender/blender-5.2.5-linux-x64/blender -b --factory-startup --python-exit-code 1 --python projects/no-shortcuts/film.py --"
NG=$(nvidia-smi --query-gpu=name --format=csv,noheader | wc -l); echo "## GPUS $NG"
for AS in v h; do
  O=out/f16$AS; rm -rf $O; mkdir -p $O
  $B --aspect $AS --out $O --check --frames 99999 > check_$AS.log 2>&1; grep -E "## CHECK" check_$AS.log
  for k in $(seq 0 $((NG-1))); do
    EXTRA=""; [ $k -gt 0 ] && EXTRA="--keep-seq"
    CUDA_VISIBLE_DEVICES=$k timeout 5400 $B --aspect $AS --preset look --device GPU --mod $k $NG --out $O $EXTRA > w${AS}$k.log 2>&1 &
    [ $k -eq 0 ] && sleep 40
  done
  wait
  el render $AS done
  grep -hE "Traceback|Error:|CAMERA_JUMPS" w${AS}*.log | grep -v HIPEW | sort | uniq | head -6
  echo "## FRAMES $AS $(ls $O/*.png | grep -vc tmp)"
  ffmpeg -v error -y -framerate 24 -start_number 0 -i $O/%04d.png -c:v libx264 -crf 10 -preset medium -pix_fmt yuv420p out/f16${AS}_3d.mp4 && el encoded $AS
  cp run16.log out/run16_$AS.log; cp check_$AS.log out/
  ( cd out && tar cf ../result16$AS.tar f16${AS}_3d.mp4 run16_$AS.log check_$AS.log )
  curl -sS -m 900 -o /tmp/put.out -w "## UPLOAD_HTTP $AS %{http_code}\n" -X PUT -H "Content-Type: application/octet-stream" -H "If-None-Match: *" --data-binary @result16$AS.tar "$(cat upload_$AS.txt)"
done
el ALL_DONE
