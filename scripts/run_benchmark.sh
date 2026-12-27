#!/usr/bin/env bash
# Run OpenVINS (ov_msckf, ROS 2) on a EuRoC ROS 2 bag and record its pose output.
#
# Usage: scripts/run_benchmark.sh [RUN_NAME] [RVIZ=false] [RATE=1.0] [EXTRA ov launch args...]
#   RUN_NAME   folder name under experiments/benchmark/results/ (default: V1_01_easy_run1)
#   RVIZ       true to open RViz with the OpenVINS display config
#   RATE       bag playback rate
#
# Environment overrides:
#   OV_WS   OpenVINS colcon workspace   (default ~/ov_ws)
#   BAG     ROS 2 bag directory         (default ~/datasets/euroc/V1_01_easy_ros2)
#   CONFIG  OpenVINS config name        (default euroc_mav)
set -euo pipefail
# Job control: without it, background jobs in a script ignore SIGINT and the recorder never stops.
set -m

RUN=${1:-V1_01_easy_run1}
RVIZ=${2:-false}
RATE=${3:-1.0}
shift $(( $# < 3 ? $# : 3 )) || true
EXTRA=("$@")

REPO=$(cd "$(dirname "$0")/.." && pwd)
OV_WS=${OV_WS:-$HOME/ov_ws}
BAG=${BAG:-$HOME/datasets/euroc/V1_01_easy_ros2}
CONFIG=${CONFIG:-euroc_mav}
OUT=$REPO/experiments/benchmark/results/$RUN
LOG=$REPO/experiments/benchmark/logs/$RUN

set +u; source /opt/ros/jazzy/setup.bash; source "$OV_WS/install/setup.bash"; set -u
mkdir -p "$OUT" "$LOG"
rm -rf "$OUT/pose_bag"

echo "[run] OpenVINS config=$CONFIG rviz=$RVIZ rate=$RATE extra=${EXTRA[*]:-none}"
ros2 launch ov_msckf subscribe.launch.py config:="$CONFIG" rviz_enable:="$RVIZ" "${EXTRA[@]}" \
  > "$LOG/openvins.log" 2>&1 &
OV_PID=$!
sleep 4

ros2 bag record -o "$OUT/pose_bag" /ov_msckf/poseimu /ov_msckf/odomimu > "$LOG/record.log" 2>&1 &
REC_PID=$!
sleep 2

START=$(date +%s.%N)
ros2 bag play "$BAG" --rate "$RATE" > "$LOG/play.log" 2>&1
END=$(date +%s.%N)
sleep 3

kill -INT $REC_PID; wait $REC_PID 2>/dev/null || true
if [ "$RVIZ" = "true" ]; then
  echo "[run] playback done; close RViz or press Ctrl+C to stop OpenVINS"
  wait $OV_PID 2>/dev/null || true
else
  kill -INT $OV_PID; wait $OV_PID 2>/dev/null || true
fi

python3 -c "print(f'[run] playback wall time {float($END)-float($START):.1f} s')" | tee "$LOG/walltime.txt"
"$REPO/.venv/bin/python" "$REPO/scripts/trajectory_evaluation/bag_to_tum.py" \
  "$OUT/pose_bag" "$OUT/estimate_tum.txt" --topic /ov_msckf/poseimu
