# Environment audit

Collected on 2026-12-26 with shell commands run inside WSL (`lscpu`, `free -h`, `df -h`,
`dpkg -l`, `ros2 pkg list`, `pkg-config`) and `powershell.exe` for host-side facts.
Nothing was installed or modified during the audit.

## Host (Windows)

| Item | Value | Source |
|---|---|---|
| OS | Windows 11 Pro | `Win32_OperatingSystem` |
| Physical RAM | 15.65 GiB | `Win32_ComputerSystem` |
| GPU | Intel UHD Graphics (integrated); **no NVIDIA GPU, no CUDA** | `Win32_VideoController` |
| Camera | HP True Vision HD Camera (built-in webcam) | `Get-PnpDevice -Class Camera,Image` |

## Linux environment (WSL 2)

| Item | Value |
|---|---|
| Distribution | Ubuntu 24.04.5 LTS (Noble) |
| Kernel | 6.6.87.2-microsoft-standard-WSL2, x86_64 |
| CPU | 13th Gen Intel Core i5-1334U, 6 cores / 12 threads (visible to WSL: 12) |
| RAM visible to WSL | 5.8 GiB (capped by `.wslconfig`: `memory=6GB`, `swap=4GB`); ~1.9 GiB free at audit time, much of it used by VS Code server processes |
| Disk | 948 GiB free on `/` (ext4 VHD); 513 GiB free on `C:` |
| GPU in WSL | `/dev/dxg` present (D3D12 passthrough for WSLg rendering only); `nvidia-smi` absent |
| Display | WSLg available (`DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0`), so RViz can open windows |
| Python | 3.12.3 (system); numpy 1.26.4, scipy 1.11.4, matplotlib 3.6.3 |
| ROS 2 | **Jazzy** (`ros-jazzy-desktop` 0.11.0), includes rviz2, cv_bridge, image_transport, rosbag2 with sqlite3 and mcap storage |
| Build tools | gcc/g++ 13.3.0, cmake 3.28.3, colcon, make, git |
| OpenCV | 4.6.0 (system, C++ and Python) |
| Eigen / Boost | Eigen 3.4.0, Boost 1.83 |
| Ceres Solver | **not installed** (apt candidate `libceres-dev` 2.2.0); OpenVINS `ov_init` needs it |
| evo | **not installed** |
| ffmpeg | **not installed** |
| Camera in WSL | **none** (`/dev/video*` and `/dev/bus/usb` absent); the webcam is visible only to Windows |
| GitHub CLI | not installed; repo remote is `https://github.com/Efrata-Habte/openvins-replication-final.git` |

## Target code

| Item | Value |
|---|---|
| Repository | https://github.com/rpng/open_vins |
| Latest commit on `master` at audit time | `69488123ed`, 2025-11-30 ("Merge pull request #530 from rpng/android") → version **2025.11.30** |

The commit date is re-checked when the code is cloned, and the date of the commit actually built
goes into the report.

## Compatibility assessment

* **Ubuntu 24.04 + ROS 2 Jazzy is kept.** It is already installed, has every runtime package
  OpenVINS uses, and changing distribution would mean a second WSL install. OpenVINS's CI covers ROS 2
  Humble officially. Jazzy differences (newer gcc 13, OpenCV 4.6, Ceres 2.2, Python 3.12, `cv_bridge`
  header name) may need small compatibility patches. Each one will be recorded in
  `docs/troubleshooting.md` and the report.
* **Memory is the main build risk.** About 2 GiB is free in a 6 GiB VM. OpenVINS's template-heavy
  C++ units can use more than 1 GiB per compiler process. Mitigation: build with
  `MAKEFLAGS=-j2 colcon build --parallel-workers 1`. Optionally raise `memory=` in
  `C:\Users\<user>\.wslconfig` to 8–10 GB (the host has 15.6 GiB) and run `wsl --shutdown`.
* **No NVIDIA GPU.** cuVSLAM (Isaac ROS Visual SLAM) needs CUDA on an NVIDIA GPU (Jetson or
  discrete GPU), so it cannot run here. Paper 7 is analysed from its paper and documentation only.
* **Webcam not visible in WSL.** For the handheld experiment, record on the phone (camera + IMU) and
  copy the files in; this is what is recommended anyway, because OpenVINS needs an IMU. The laptop
  webcam cannot be walked in a loop and has no IMU.

## Packages still to install (Phase 4, after approval)

`libceres-dev` (apt), `evo` (pip, user scope or venv), `ffmpeg` (apt, needed for handheld video
frame extraction), `rosbags` (pip, for converting the dataset to ROS 2 bags if needed).
