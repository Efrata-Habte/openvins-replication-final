#!/usr/bin/env python3
"""Extract a pose topic from a ROS 2 bag into a TUM trajectory file.

TUM format, one pose per line:  timestamp tx ty tz qx qy qz qw
The timestamp is the message header stamp (sensor time), not the bag receive time, so the
estimate lines up with the dataset ground truth.

Supported message types: geometry_msgs/PoseWithCovarianceStamped, geometry_msgs/PoseStamped,
nav_msgs/Odometry.

Usage:
  python3 bag_to_tum.py <ros2_bag_dir> <out.txt> [--topic /ov_msckf/poseimu]
"""
import argparse

from rosbags.highlevel import AnyReader
from pathlib import Path


def pose_of(msg):
    p = msg.pose
    if hasattr(p, "pose"):  # PoseWithCovariance / Odometry.pose
        p = p.pose
    return p.position, p.orientation


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bag")
    ap.add_argument("out")
    ap.add_argument("--topic", default="/ov_msckf/poseimu")
    a = ap.parse_args()

    rows = []
    with AnyReader([Path(a.bag)]) as reader:
        conns = [c for c in reader.connections if c.topic == a.topic]
        if not conns:
            raise SystemExit(f"topic {a.topic} not in bag; have: "
                             f"{sorted({c.topic for c in reader.connections})}")
        for conn, _, raw in reader.messages(connections=conns):
            msg = reader.deserialize(raw, conn.msgtype)
            t = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
            pos, q = pose_of(msg)
            rows.append((t, pos.x, pos.y, pos.z, q.x, q.y, q.z, q.w))

    rows.sort()
    # drop exact duplicate stamps (can occur if a pose is republished)
    dedup = [r for i, r in enumerate(rows) if i == 0 or r[0] != rows[i - 1][0]]
    with open(a.out, "w") as f:
        f.write("# timestamp tx ty tz qx qy qz qw\n")
        for r in dedup:
            f.write("%.9f %.6f %.6f %.6f %.9f %.9f %.9f %.9f\n" % r)
    print(f"wrote {len(dedup)} poses ({rows[-1][0] - rows[0][0]:.1f} s) to {a.out}")


if __name__ == "__main__":
    main()
