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
  < /dev/null > "$LOG/openvins.log" 2>&1 &
OV_PID=$!
REC_PID=
# If the script is interrupted (Ctrl+C), do not leave OpenVINS or the recorder running.
trap 'kill -INT $OV_PID $REC_PID 2>/dev/null || true' EXIT
sleep 4

ros2 bag record -o "$OUT/pose_bag" /ov_msckf/poseimu /ov_msckf/odomimu \
  < /dev/null > "$LOG/record.log" 2>&1 &   # no stdin: a background job that reads the terminal is paused
REC_PID=$!
for _ in $(seq 15); do sleep 1; grep -q "All requested topics are subscribed" "$LOG/record.log" && break; done
grep -q "All requested topics are subscribed" "$LOG/record.log" || { echo "[run] ERROR: the recorder did not start, see $LOG/record.log"; exit 1; }

START=$(date +%s.%N)
ros2 bag play "$BAG" --rate "$RATE" > "$LOG/play.log" 2>&1
END=$(date +%s.%N)
sleep 3

kill -INT $REC_PID; wait $REC_PID 2>/dev/null || true
if [ "$RVIZ" = "true" ]; then
  read -rp "[run] playback done; press Enter to close RViz and save the trajectory " || true
fi
kill -INT $OV_PID; wait $OV_PID 2>/dev/null || true

python3 -c "print(f'[run] playback wall time {float($END)-float($START):.1f} s')" | tee "$LOG/walltime.txt"
"$REPO/.venv/bin/python" "$REPO/scripts/trajectory_evaluation/bag_to_tum.py" \
  "$OUT/pose_bag" "$OUT/estimate_tum.txt" --topic /ov_msckf/poseimu
