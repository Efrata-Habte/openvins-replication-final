# OpenVINS replication on EuRoC V1_01_easy

Replication of OpenVINS (Geneva et al., ICRA 2020) in ROS 2 Jazzy, with ATE and RPE against ground
truth and a comparison with cuVSLAM (Korovko et al., 2025). Course assignment, combination 16.

## Results

| Configuration | ATE position | ATE rotation |
|---|---|---|
| Stereo, longer IMU queue | 0.044 m | 0.583 deg |
| One camera, longer IMU queue | 0.053 m | 0.539 deg |
| Stereo, released code (4 runs) | 0.108 to 0.190 m | 2.04 to 4.80 deg |
| Stereo, released code (run 4) | diverged | diverged |
| Paper, stereo (mean of ten runs) | 0.061 m | 0.856 deg |

The released code loses IMU messages on this computer. See problem 5 in
[docs/troubleshooting.md](docs/troubleshooting.md).

## Requirements

Ubuntu 24.04, ROS 2 Jazzy (desktop), about 6 GB of memory and 10 GB of free disk space.
Tested in WSL 2. The full environment is in [docs/environment_setup.md](docs/environment_setup.md).

```bash
sudo apt install libceres-dev libeigen3-dev python3-colcon-common-extensions python3-venv
git clone https://github.com/Efrata-Habte/openvins-replication-final.git ~/openvins-replication-final
cd ~/openvins-replication-final
python3 -m venv --system-site-packages .venv
.venv/bin/pip install evo==1.38.3 rosbags==0.11.11 remotezip==0.12.6 markdown
```

## 1. Build OpenVINS

```bash
mkdir -p ~/ov_ws/src && cd ~/ov_ws/src
git clone https://github.com/rpng/open_vins.git && cd open_vins
git checkout 69488123ed9362dd44b6f28e7f4680abbff1442b
git apply ~/openvins-replication-final/patches/openvins-jazzy-headers.patch
git apply ~/openvins-replication-final/patches/openvins-imu-queue.patch
cd ~/ov_ws && source /opt/ros/jazzy/setup.bash
MAKEFLAGS=-j2 colcon build --parallel-workers 1 --cmake-args -DCMAKE_BUILD_TYPE=Release
```

Leave out the second patch to reproduce the released behaviour.

## 2. Download the dataset

Downloads only V1_01_easy (1.5 GB) from the EuRoC archive, verifies it and converts it to ROS 2.

```bash
cd ~/openvins-replication-final
.venv/bin/python scripts/dataset_setup/fetch_euroc_sequence.py --seq V1_01_easy --to-ros2
```

## 3. Run and evaluate

```bash
# one run with RViz; press Enter when playback ends
bash scripts/run_benchmark.sh V1_01_easy_rviz true 1.0

# repeated runs without RViz, evaluated automatically
bash scripts/run_repeats.sh V1_01_easy_imuqueue_run 1 4
bash scripts/run_repeats.sh V1_01_easy_mono_run 1 3 max_cameras:=1 use_stereo:=false

# evaluate a single run
R=experiments/benchmark/results/V1_01_easy_rviz
bash scripts/trajectory_evaluation/evaluate.sh $R/estimate_tum.txt \
  ~/ov_ws/src/open_vins/ov_data/euroc_mav/V1_01_easy.txt $R/eval
```

Use the ground truth from the OpenVINS repository, as above. The original EuRoC file for this
sequence has incorrect orientations.

`scripts/trajectory_evaluation/summarize.py` collects all evaluated runs into `experiments/benchmark/summary.csv`, and
`scripts/trajectory_evaluation/make_figures.py` draws the report figures from it. It also needs
`V1_01_easy_run1`, a run of the released code.

## Contents

| Path | Content |
|---|---|
| `scripts/` | Download, run, evaluation and figure scripts |
| `patches/` | The two changes made to OpenVINS |
| `experiments/benchmark/summary.csv` | ATE, RPE, IMU updates and frame time for every run |
| `experiments/benchmark/results/` | Estimated trajectory of each run (TUM format) |
| `docs/` | Environment, paper notes and problems encountered |
| `report/` | Technical report |

Screen recordings:

- Stereo run (Part 3): https://drive.google.com/file/d/1jp28h2IhC4RRQ8_qdxm3unzx7CIKEaBv/view
- Handheld run (Part 5): https://drive.google.com/file/d/1HAmiPPO2pjKbm1Ks4cLUFpmszMLgOftP/view
- Recording the handheld walk (Part 5): https://drive.google.com/file/d/1n5YTse5xxdKpUuo3yK_t_lhdzXddK8jO/view
- One-camera run (Part 6): https://drive.google.com/file/d/1n6Gkexcj63-xcSX5WJrZkKPBb5JpZK_5/view

## Handheld experiment (Part 5)

Done with Zeamanuel Mebit. Code, configuration and trajectory are in
[Openvins-handheld](https://github.com/Efrata-Habte/Openvins-handheld); the write-up is Appendix A of
the report. The estimated loop is 62.1 m long with an end-point error of 1.26 m (2.0%).
