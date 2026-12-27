#!/usr/bin/env bash
# Repeat the benchmark and evaluate every run. Runs are sequential so they do not compete for CPU.
# Usage: scripts/run_repeats.sh PREFIX FIRST LAST [EXTRA ov launch args...]
#   e.g. scripts/run_repeats.sh V1_01_easy_mono_run 1 10 max_cameras:=1 use_stereo:=false
set -uo pipefail
P=$1; A=$2; B=$3; shift 3
R=$(cd "$(dirname "$0")/.." && pwd)
GT=${GT:-$HOME/ov_ws/src/open_vins/ov_data/euroc_mav/V1_01_easy.txt}
for i in $(seq "$A" "$B"); do
  N=$P$i; O=$R/experiments/benchmark/results/$N
  timeout -k 10 260 bash "$R/scripts/run_benchmark.sh" "$N" false 1.0 "$@" || { echo "$N FAILED (run)"; continue; }
  bash "$R/scripts/trajectory_evaluation/evaluate.sh" "$O/estimate_tum.txt" "$GT" "$O/eval" \
    < /dev/null > "$R/experiments/benchmark/logs/$N/eval.log" 2>&1 || { echo "$N FAILED (eval)"; continue; }
  echo "$N ATE $(awk '/rmse/{print $2}' "$O/eval/ape_trans.txt") m / $(awk '/rmse/{print $2}' "$O/eval/ape_rot.txt") deg"
done
