#!/usr/bin/env bash
# Keep a local copy of the resumable state of the Colab run, so a disconnect or a quota hit loses nothing.
#   scripts/colab_sync.sh [session] [remote_state_dir]       (default: qwen /content/state)
# Every 2 min: small result files; every 8 min: the training checkpoint. Local copy: runs/colab_state/
# To resume on another account/GPU: colab new --gpu T4 (new login), upload the dataset parts, then
#   colab upload runs/colab_state/<file> /content/resume/state/<file>   (for each file)
#   colab exec -f finetuning/kaggle/qwen4b/run.py       -> it skips finished stages and continues training from the checkpoint.
S=${1:-qwen}; R=${2:-/content/state}; L=runs/colab_state; mkdir -p "$L"; n=0
while true; do
  for f in $(echo "" | colab ls -s "$S" "$R" 2>/dev/null | grep -E '\.json$'); do
    colab download -s "$S" "$R/$f" "$L/$f" >/dev/null 2>&1 && echo "[sync $(date +%H:%M:%S)] $f"
  done
  if [ $((n % 4)) -eq 0 ]; then
    colab download -s "$S" "$R/ckpt.pt" "$L/ckpt.pt.new" >/dev/null 2>&1 && mv "$L/ckpt.pt.new" "$L/ckpt.pt" && echo "[sync $(date +%H:%M:%S)] ckpt.pt $(du -h "$L/ckpt.pt" | cut -f1)"
  fi
  n=$((n+1)); sleep 120
done
