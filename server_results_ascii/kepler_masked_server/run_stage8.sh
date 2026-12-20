#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p logs results/stage8
export MASKED_WORKERS=30
export MASKED_JAC_WORKERS=8
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONUNBUFFERED=1

{
  echo "=== host info $(date -u +%FT%TZ) ==="
  lscpu | grep -E "Model name|^CPU\(s\)|Thread|Core|Socket"
  echo "nproc=$(nproc)"
  free -h
} > logs/host_info.txt 2>&1

echo "[$(date -u +%FT%TZ)] baseline (MASKED_MAX_NFEV=150, jac_workers=8/mode=32 tasks) start" > logs/run.log
MASKED_MAX_NFEV=150 MASKED_VERBOSE=2 python3 -u stage8/masked_fit.py > logs/baseline.log 2>&1
rc=$?
cp results/stage8/masked_fit.csv results/stage8/masked_fit_baseline_nfev150.csv 2>/dev/null
echo "[$(date -u +%FT%TZ)] baseline finished rc=$rc" >> logs/run.log

echo "[$(date -u +%FT%TZ)] full (MASKED_MAX_NFEV=800) start" >> logs/run.log
MASKED_MAX_NFEV=800 MASKED_VERBOSE=2 python3 -u stage8/masked_fit.py > logs/full.log 2>&1
rc=$?
cp results/stage8/masked_fit.csv results/stage8/masked_fit_full_nfev800.csv 2>/dev/null
echo "[$(date -u +%FT%TZ)] full finished rc=$rc" >> logs/run.log
echo "[$(date -u +%FT%TZ)] ALL DONE" >> logs/run.log
