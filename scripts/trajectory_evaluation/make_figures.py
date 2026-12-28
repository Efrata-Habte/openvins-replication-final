#!/usr/bin/env python3
"""Draw the report figures from the saved trajectories.

Usage: make_figures.py [--gt GROUND_TRUTH_TUM] [--out report/figures]
Alignment is SE(3) without scale, as in evaluate.sh.
"""
import argparse
import copy
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from evo.core import sync
from evo.tools import file_interface

REPO = Path(__file__).resolve().parents[2]
RES = REPO / "experiments/benchmark/results"
INK, MUTED, GRID = "#1f1f1e", "#6b6a66", "#e4e3df"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
STEREO, STOCK, MONO = "V1_01_easy_imuqueue_run1", "V1_01_easy_run1", "V1_01_easy_mono_run1"

plt.rcParams.update({
    "font.size": 9, "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "lines.linewidth": 1.6, "legend.frameon": False, "savefig.dpi": 200,
})


def load(gt, run):
    est = file_interface.read_tum_trajectory_file(str(RES / run / "estimate_tum.txt"))
    ref, est = sync.associate_trajectories(copy.deepcopy(gt), est, max_diff=0.02)
    est.align(ref)
    t = ref.timestamps - gt.timestamps[0]
    return t, ref.positions_xyz, est.positions_xyz


def save(fig, out, name):
    fig.savefig(out / f"{name}.png", bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default=str(Path.home() / "ov_ws/src/open_vins/ov_data/euroc_mav/V1_01_easy.txt"))
    ap.add_argument("--out", default=str(REPO / "report/figures"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    gt = file_interface.read_tum_trajectory_file(a.gt)

    # 1. trajectory against ground truth: top view and height
    t, ref, est = load(gt, STEREO)
    fig, (l, r) = plt.subplots(1, 2, figsize=(7.2, 3.3), width_ratios=[1, 1.25], layout="constrained")
    l.plot(ref[:, 0], ref[:, 1], color=INK, lw=1.2, ls="--", label="Ground truth")
    l.plot(est[:, 0], est[:, 1], color=BLUE, lw=1.2, label="OpenVINS stereo")
    l.set(xlabel="x (m)", ylabel="y (m)", title="Top view", aspect="equal")
    r.plot(t, ref[:, 2], color=INK, lw=1.2, ls="--")
    r.plot(t, est[:, 2], color=BLUE, lw=1.2)
    r.set(xlabel="Time (s)", ylabel="z (m)", title="Height")
    fig.legend(*l.get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, 0.0), ncols=2)
    save(fig, out, "trajectory")

    # 2. position error over time, original against longer IMU queue
    fig, ax = plt.subplots(figsize=(7.2, 2.6), layout="constrained")
    for run, c, ls, name in ((STOCK, ORANGE, "-", "Original IMU queue (run 1)"), (STEREO, BLUE, "-", "Longer IMU queue")):
        t, ref, est = load(gt, run)
        ax.plot(t, np.linalg.norm(ref - est, axis=1), color=c, ls=ls, lw=1.4, label=name)
    ax.set(xlabel="Time (s)", ylabel="Position error (m)", ylim=(0, None))
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, 0.0), ncols=2)
    save(fig, out, "error_over_time")

    # 3. RPE by segment length
    d = [8, 16, 24, 32, 40, 48]
    rows = {r["run"]: r for r in csv.DictReader(open(RES.parent / "summary.csv"))}
    def rmse(run, kind, x):
        return float(rows[run][f"rpe_{x}m_{'m' if kind == 'trans' else 'deg'}"])
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.8), layout="constrained")
    for ax, kind, unit in zip(axes, ("trans", "rot"), ("Translation RPE (m)", "Rotation RPE (deg)")):
        for run, c, m, name in ((STOCK, ORANGE, "s", "Original IMU queue (run 1)"),
                                (STEREO, BLUE, "o", "Longer IMU queue, stereo"),
                                (MONO, AQUA, "^", "Longer IMU queue, one camera")):
            ax.plot(d, [rmse(run, kind, x) for x in d], color=c, marker=m, ms=5, label=name)
        ax.set(xlabel="Segment length (m)", ylabel=unit, xticks=d, ylim=(0, None))
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, 0.0), ncols=3)
    save(fig, out, "rpe_segments")
    print("figures in", out)


if __name__ == "__main__":
    main()
