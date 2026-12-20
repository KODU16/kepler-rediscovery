#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p logs results/stage8/validation
export VALIDATION_WORKERS=32
export VALIDATION_MAX_NFEV=300
export VALIDATION_STARTS=8
export VALIDATION_FOLDS=5
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONUNBUFFERED=1

{
  echo "=== host info $(date -u +%FT%TZ) ==="
  lscpu | grep -E "Model name|^CPU\(s\)|Thread|Core|Socket"
  echo "nproc=$(nproc)"
  free -h
} > logs/host_info.txt 2>&1

echo "[$(date -u +%FT%TZ)] validation study start (workers=32 tasks=52 max_nfev=300 starts=8 folds=5)" > logs/run.log
python3 -u stage8/validation_study.py > logs/validation.log 2>&1
rc=$?
echo "[$(date -u +%FT%TZ)] validation study finished rc=$rc" >> logs/run.log
if [ $rc -eq 0 ]; then
  cp results/stage8/validation/runs.csv results/stage8/validation/runs_full.csv 2>/dev/null
  cp results/stage8/validation/summary.csv results/stage8/validation/summary_full.csv 2>/dev/null
  echo "[$(date -u +%FT%TZ)] ALL DONE" >> logs/run.log
fi
