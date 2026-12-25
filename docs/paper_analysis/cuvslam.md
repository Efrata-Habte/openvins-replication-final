# Paper 7: cuVSLAM

A. Korovko, D. Slepichev, A. Efitorov, A. Dzhumamuratova, V. Kuznetsov, J. Biswas, H. Rabeti and
S. Pouya, "cuVSLAM: CUDA accelerated visual odometry and mapping," arXiv:2506.04359v3 [cs.RO],
Jul. 2025. PDF read: arXiv v3, 23 pages. Page numbers below are PDF pages.

| Field | Answer |
|---|---|
| Problem addressed | Robots need real-time, accurate visual SLAM on low-power edge computers. Existing systems struggle with real-time speed on constrained hardware, support few sensor configurations and do not use hardware acceleration (p. 1). cuVSLAM is a CUDA-accelerated VSLAM library for 1 to 32 cameras in any arrangement, with optional IMU and depth (p. 1–2). |
| Method, in 4 to 6 steps | **S1** Keypoint selection: the image is split into an N×M grid and the top-k "Good Features to Track" (Shi–Tomasi) corners are taken per cell, giving an even spread (p. 3, Eq. 1). <br>**S2** 2D tracking: coarse-to-fine pyramidal Lucas–Kanade with a normalised cross-correlation check at each step to reject bad tracks. When too few tracks survive, a keyframe is created and features are tracked left-to-right across cameras (p. 3–4). <br>**S3** Pose estimation: at keyframes, landmarks are triangulated into a local map. Every frame's pose is solved by PnP, minimising reprojection error to local-map landmarks (p. 3–4, Eqs. 2, 4). <br>**S4** Local refinement: asynchronous sparse bundle adjustment on the GPU, using the Schur complement (p. 3, Eq. 3). <br>**S5** Visual-inertial mode: visual-only start-up, then gravity and IMU bias estimation, then per-frame VI pose estimation with IMU preintegration factors, then VI bundle adjustment of the local map (p. 5–6, Eqs. 7–9). <br>**S6** Backend (SLAM mode): kd-tree search for nearby past keyframes, landmark re-tracking, relative pose estimation and pose-graph optimisation for loop closure (p. 7–8, Eqs. 14–15). |
| Sensors and datasets | Mono, stereo or multi-stereo RGB cameras (up to 32), optional IMU and depth (p. 1). Datasets (p. 9): EuRoC and KITTI (stereo); EuRoC and TUM-VI Room (stereo-inertial); AR-table, ICL-NUIM and TUM RGB-D (mono-depth); TartanAir V2, TartanGround and the proprietary R2B (multi-stereo). Runtime hardware: Intel i7-14700 + RTX 4090 desktop and Jetson AGX Orin 64 GB (p. 8); Jetson Orin Nano (p. 20). |
| Metric | Average relative translation error avgRTE (%), average rotation error avgRE (deg), and RMSE APE (m) after alignment **with scale correction**, computed with evo (p. 9). Also RMSE RPE over 1 s segments for TUM-VI (Table 4, p. 16), track-call time in ms and CPU/GPU utilisation (Table 1, p. 8). |
| Main result, with its table and page | Table 2, p. 9, **EuRoC, stereo-inertial**: cuVSLAM Odom avgRTE 0.39 %, avgRE 2.69°, RMSE APE **0.19 m**; cuVSLAM SLAM 0.29 % / 2.27° / 0.13 m (ORB-SLAM3: 0.066 m). **EuRoC, stereo** (V2_03 excluded): Odom 0.13 m, SLAM 0.054 m. These are averages over the EuRoC sequences; no per-sequence EuRoC numbers are given. Runtime, Table 1, p. 8: stereo-inertial track call 1.3 ms (RTX 4090) / 3.8 ms (Jetson AGX Orin); stereo 0.4 / 1.8 ms. |
| One limitation the authors state | "While single-camera configurations can maintain tracking in feature-poor environments only briefly—typically relying on IMU or depth sensor fusion—our multi-camera approach preserves stable and reliable visual tracking over extended periods" (p. 12). Also stated: scale-corrected translation results "may not be meaningful for some datasets", so rotation error should be the primary metric (p. 10). Mono-depth at 720p overloads the Jetson AGX Orin and skips about half the frames (p. 20). |
| Read in full: yes | |

## Notes relevant to this project

* **Not executed here.** cuVSLAM (Isaac ROS Visual SLAM, PyCuVSLAM) needs CUDA on an NVIDIA GPU,
  and the project machine has only Intel UHD graphics (see `docs/environment_setup.md`). All
  cuVSLAM numbers in this project are quoted from the paper.
* **No per-sequence EuRoC result.** The paper gives one average over the EuRoC sequences per
  mode (Table 2), so it shares no individually reported sequence with OpenVINS. Following the
  assignment's rule, the replication uses V1_01_easy, which OpenVINS reports (Table II, p. 6).
* **Metric caveat.** cuVSLAM's APE uses scale correction (Sim(3)), OpenVINS's ATE uses SE(3)/4-DoF
  alignment without scale, and the sequence sets differ (cuVSLAM stereo-inertial includes V2_03;
  OpenVINS excludes it). The numbers are indicative, not strictly comparable.
* The introduction claims "position errors under 5cm on the EuRoC dataset" (p. 1). The closest
  Table 2 figure is stereo SLAM, 0.054 m. The stereo-inertial figures are 0.13–0.19 m.
