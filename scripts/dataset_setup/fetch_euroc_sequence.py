#!/usr/bin/env python3
"""Fetch one EuRoC MAV sequence (ROS 1 bag) without downloading the whole room archive.

ETH now serves EuRoC only as per-room zip archives (vicon_room1.zip is 5.6 GiB, holding the
V1_01/V1_02/V1_03 bags and ASL folders). This script:

  1. reads the remote zip's central directory over HTTP range requests,
  2. downloads only the compressed bytes of the requested .bag entry with resumable curl,
  3. inflates them locally and checks the CRC-32 stored in the zip,
  4. optionally converts the ROS 1 bag to a ROS 2 bag with `rosbags-convert`.

Usage:
  python3 fetch_euroc_sequence.py --seq V1_01_easy --out ~/datasets/euroc [--to-ros2]

Requires: remotezip, rosbags (pip), curl.
"""
import argparse
import os
import struct
import subprocess
import sys
import zlib

ROOMS = {
    # room archive -> ETH Research Collection bitstream id (record 20.500.11850/690084)
    "vicon_room1": "02ecda9a-298f-498b-970c-b7c44334d880",
    "vicon_room2": "ea12bc01-3677-4b4c-853d-87c7870b8c44",
    "machine_hall": "7b2419c1-62b5-4714-b7f8-485e5fe3e5fe",
}
URL = "https://www.research-collection.ethz.ch/server/api/core/bitstreams/{}/content"


def room_of(seq: str) -> str:
    return {"V1": "vicon_room1", "V2": "vicon_room2", "MH": "machine_hall"}[seq[:2]]


def locate_entry(url: str, name: str):
    from remotezip import RemoteZip

    with RemoteZip(url) as z:
        info = z.getinfo(name)
        if info.compress_type not in (0, 8):
            sys.exit(f"unsupported compression {info.compress_type}")
        z.fp.seek(info.header_offset)
        hdr = z.fp.read(30)
        n, e = struct.unpack("<HH", hdr[26:30])
        start = info.header_offset + 30 + n + e
        return start, info.compress_size, info.file_size, info.CRC, info.compress_type


def download_range(url: str, start: int, size: int, path: str, attempts: int = 50):
    for _ in range(attempts):
        have = os.path.getsize(path) if os.path.exists(path) else 0
        if have >= size:
            return
        print(f"  downloading bytes {have}..{size} ({100 * have / size:.1f} %)", flush=True)
        with open(path, "ab") as f:
            subprocess.run(
                ["curl", "-sSL", "--retry", "3", "--speed-limit", "1024", "--speed-time", "20", "-r", f"{start + have}-{start + size - 1}", url],
                stdout=f,
                check=False,
            )
    sys.exit("download did not complete")


def inflate_and_verify(src: str, dst: str, crc_expected: int, size_expected: int, method: int):
    d = zlib.decompressobj(-15) if method == 8 else None
    crc, n = 0, 0
    with open(src, "rb") as fi, open(dst, "wb") as fo:
        while chunk := fi.read(16 << 20):
            out = d.decompress(chunk) if d else chunk
            crc = zlib.crc32(out, crc)
            n += len(out)
            fo.write(out)
        if d:
            out = d.flush()
            crc = zlib.crc32(out, crc)
            n += len(out)
            fo.write(out)
    ok = (crc & 0xFFFFFFFF) == crc_expected and n == size_expected
    print(f"  size {n} (expected {size_expected}), CRC-32 {crc:08x} (expected {crc_expected:08x}): "
          f"{'OK' if ok else 'MISMATCH'}")
    if not ok:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seq", default="V1_01_easy")
    ap.add_argument("--out", default=os.path.expanduser("~/datasets/euroc"))
    ap.add_argument("--to-ros2", action="store_true", help="also convert to a ROS 2 bag")
    a = ap.parse_args()

    os.makedirs(a.out, exist_ok=True)
    room = room_of(a.seq)
    url = URL.format(ROOMS[room])
    entry = f"{room}/{a.seq}/{a.seq}.bag"
    bag = os.path.join(a.out, f"{a.seq}.bag")
    raw = bag + ".deflate"

    if not os.path.exists(bag):
        print(f"[1/3] locating {entry} in {room}.zip")
        start, csize, fsize, crc, method = locate_entry(url, entry)
        print(f"  offset {start}, compressed {csize} B, uncompressed {fsize} B")
        print("[2/3] downloading compressed entry (resumable)")
        download_range(url, start, csize, raw)
        print("[3/3] inflating and verifying CRC")
        inflate_and_verify(raw, bag, crc, fsize, method)
        os.remove(raw)
    else:
        print(f"{bag} exists, skipping download")

    if a.to_ros2:
        ros2 = os.path.join(a.out, f"{a.seq}_ros2")
        if os.path.exists(ros2):
            print(f"{ros2} exists, skipping conversion")
        else:
            print("converting to ROS 2 bag (sqlite3)")
            exe = os.path.join(os.path.dirname(sys.executable), "rosbags-convert")
            subprocess.run([exe if os.path.exists(exe) else "rosbags-convert",
                            "--src", bag, "--dst", ros2,
                            "--src-typestore", "ros1_noetic", "--dst-typestore", "ros2_jazzy"],
                           check=True)


if __name__ == "__main__":
    main()
