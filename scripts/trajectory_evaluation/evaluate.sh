#!/usr/bin/env bash
# Evaluate an estimated TUM trajectory against ground truth with evo.
#
# Usage: scripts/trajectory_evaluation/evaluate.sh <estimate_tum.txt> <groundtruth_tum.txt> <out_dir>
#
# Produces in <out_dir>:
#   ape_trans.txt / ape_rot.txt       ATE (SE(3) Umeyama alignment, no scale): translation [m], rotation [deg]
#   rpe_trans_<d>m.txt                RPE translation over d metres of travel (d = 8 16 24 32 40 48, as in
#                                     OpenVINS Table III), all pose pairs
#   rpe_rot_<d>m.txt                  RPE rotation [deg] over the same segments
#   *.zip                             evo result files (for evo_res)
#   plots/*.png|pdf                   trajectory and error plots
set -euo pipefail
EST=$1; GT=$2; OUT=$3
REPO=$(cd "$(dirname "$0")/../.." && pwd)
EVO=$REPO/.venv/bin
mkdir -p "$OUT/plots"
export MPLBACKEND=Agg

# evo saves plots without a display when plot_backend is Agg
"$EVO/evo_config" set plot_backend Agg plot_seaborn_style whitegrid plot_figsize 7 5 \
  plot_axis_marker_scale 0 plot_reference_linestyle -- plot_reference_color black \
  plot_export_format pdf > /dev/null

common=(tum "$GT" "$EST" --align --t_max_diff 0.02 --no_warnings)

"$EVO/evo_ape" "${common[@]}" --pose_relation trans_part \
  --save_results "$OUT/ape_trans.zip" --save_plot "$OUT/plots/ape_trans.pdf" --plot_mode xy \
  | tee "$OUT/ape_trans.txt"
"$EVO/evo_ape" "${common[@]}" --pose_relation angle_deg \
  --save_results "$OUT/ape_rot.zip" | tee "$OUT/ape_rot.txt"

for d in 8 16 24 32 40 48; do
  "$EVO/evo_rpe" "${common[@]}" --pose_relation trans_part --delta $d --delta_unit m --all_pairs \
    --save_results "$OUT/rpe_trans_${d}m.zip" | tee "$OUT/rpe_trans_${d}m.txt"
  "$EVO/evo_rpe" "${common[@]}" --pose_relation angle_deg --delta $d --delta_unit m --all_pairs \
    --save_results "$OUT/rpe_rot_${d}m.zip" | tee "$OUT/rpe_rot_${d}m.txt"
done
# short-horizon RPE: evo has no seconds unit, so use 20 frames = about 1 s at the 20 Hz camera rate
"$EVO/evo_rpe" "${common[@]}" --pose_relation trans_part --delta 20 --delta_unit f --all_pairs \
  --save_results "$OUT/rpe_trans_1s.zip" --save_plot "$OUT/plots/rpe_trans_1s.pdf" \
  | tee "$OUT/rpe_trans_1s.txt"

# trajectory overlay plots (aligned)
"$EVO/evo_traj" tum "$EST" --ref "$GT" --align --t_max_diff 0.02 --no_warnings \
  --save_plot "$OUT/plots/trajectory.pdf" --plot_mode xyz > /dev/null
echo "results in $OUT"
