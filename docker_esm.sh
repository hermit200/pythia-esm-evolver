#!/usr/bin/env bash

IMAGE="biochunan/esmfold-image:nonroot-devel"

if [[ $# -lt 3 ]]; then
  echo "args: $0 <input_fasta> <outdir> <logdir> [gpu]"
  exit 1
fi

INPUT="$1"   # 输入 fasta
OUTDIR="$2"  # 输出目录
LOGDIR="$3"  # 日志目录
GPU="${4:-0}" # 可选，默认0

mkdir -p "$OUTDIR" "$LOGDIR"

fname=$(basename "$INPUT")
base="${fname%.*}"

echo "[GPU$GPU] $fname"

# make sure no existing container
docker rm -f esmfold_run 2>/dev/null || true

#run docker only input dir is mounted
docker run --gpus "device=$GPU" --name esmfold_run \
  -v "$(dirname "$(realpath "$INPUT")")":/home/vscode/input \
  "$IMAGE" \
  -i /home/vscode/input/"$fname" \
  -o /home/vscode/output \
  --chunk-size 16 --max-tokens-per-batch 1024 \
  > "$LOGDIR/${base}.gpu${GPU}.log" \
  2> "$LOGDIR/${base}.gpu${GPU}.err"

# cp output
docker cp esmfold_run:/home/vscode/output/. "$OUTDIR"

# clean up
docker rm -f esmfold_run