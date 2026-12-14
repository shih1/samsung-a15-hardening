#!/usr/bin/env bash
set -euo pipefail

echo "Starting free-space encrypted overwrite on connected Android device..."
adb shell '
mkdir -p /sdcard/.wipe_tmp
i=0
while true; do
  avail_kb=$(df -k /sdcard | tail -n 1 | awk "{print \$4}")
  if [ "$avail_kb" -lt 1500000 ]; then
    echo "Reached target (~1.5 GB buffer left: ${avail_kb} KB). Stopping."
    break
  fi
  chunk_mb=4096
  if [ "$avail_kb" -lt 6000000 ]; then
    chunk_mb=512
  fi
  echo "Writing chunk $i (${chunk_mb} MB) | avail=${avail_kb} KB"
  dd if=/dev/zero of="/sdcard/.wipe_tmp/chunk_${i}.bin" bs=1048576 count=$chunk_mb 2>/dev/null || break
  i=$((i+1))
done
sync
df -h /sdcard
rm -rf /sdcard/.wipe_tmp
sync
echo "OVERWRITE COMPLETE AND CLEANED"
df -h /sdcard
'
