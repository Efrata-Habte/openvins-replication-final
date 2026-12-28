#!/usr/bin/env python3
"""Collect the metrics of every evaluated run into experiments/benchmark/summary.csv."""
import csv
import re
from pathlib import Path

B = Path(__file__).resolve().parents[2] / "experiments/benchmark"
SEG = [8, 16, 24, 32, 40, 48]


def rmse(f):
    return re.search(r"rmse\s+([\d.]+)", f.read_text())[1]


def main():
    rows = []
    for ev in sorted(B.glob("results/*/eval")):
        run = ev.parent.name
        row = {"run": run, "ate_m": rmse(ev / "ape_trans.txt"), "ate_deg": rmse(ev / "ape_rot.txt"),
               "rpe_20frames_m": rmse(ev / "rpe_trans_1s.txt")}
        for kind, unit in (("trans", "m"), ("rot", "deg")):
            for d in SEG:
                row[f"rpe_{d}m_{unit}"] = rmse(ev / f"rpe_{kind}_{d}m.txt")
        meta = (ev.parent / "pose_bag/metadata.yaml").read_text()
        row["imu_updates_recorded"] = re.search(r"name: /ov_msckf/odomimu.*?message_count: (\d+)", meta, re.S)[1]
        hz = [float(x) for x in re.findall(r"\(([\d.]+) hz", (B / "logs" / run / "openvins.log").read_text(errors="ignore"))]
        row["mean_frame_ms"] = f"{sum(1000 / h for h in hz) / len(hz):.1f}"
        rows.append(row)
    with open(B / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("wrote", B / "summary.csv", len(rows), "runs")


if __name__ == "__main__":
    main()
