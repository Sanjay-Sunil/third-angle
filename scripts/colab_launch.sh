#!/usr/bin/env bash
# One command: new Colab T4 session -> heartbeat (keeps it alive) -> upload dataset in parallel -> unzip -> start run.py in the
# background on the VM -> sync state back here every 2 min -> fetch the log every 20 s.
#   scripts/colab_launch.sh [session-name] [run.py path] [dataset-parts dir]
# Resume on a new account: colab logout; run again with a RESUME dir that holds runs/colab_state/* (uploaded to /content/resume/state).
S=${1:-qwen}; RUN=${2:-finetuning/kaggle/qwen4b/run.py}; PARTS=${3:-/tmp/claude-1000/ftdata}; mkdir -p runs/colab runs/colab_state
colab new -s "$S" --gpu T4 || exit 1
( while true; do echo '!echo hb' | colab exec -s "$S" --timeout 60 >/dev/null 2>&1; sleep 45; done ) & HB=$!   # heartbeat
ls "$PARTS"/part_* | xargs -P 4 -I{} sh -c 'colab upload -s '"$S"' {} /content/$(basename {}) >/dev/null 2>&1 && echo uploaded $(basename {})'
printf '%s\n' '!cd /content && cat part_* > ft.zip && rm part_* && mkdir -p ft && unzip -q -o ft.zip -d ft && rm ft.zip && ls ft && sha256sum ft/train/manifest.sha256 | cut -c1-20' | colab exec -s "$S" --timeout 300
if [ -d runs/colab_state ] && ls runs/colab_state/* >/dev/null 2>&1; then
  for f in runs/colab_state/*; do colab upload -s "$S" "$f" "/content/resume/state/$(basename "$f")" >/dev/null 2>&1 && echo "resume file $(basename "$f")"; done
fi
colab upload -s "$S" "$RUN" /content/run.py
printf '%s\n' '!cd /content && nohup python run.py > /content/run.log 2>&1 &' | colab exec -s "$S" --timeout 30
echo "RUN STARTED $(date +%H:%M:%S)"
scripts/colab_sync.sh "$S" /content/state &
while true; do colab download -s "$S" /content/run.log runs/colab/run.log >/dev/null 2>&1; sleep 20; done
