# Paper 8: OpenVINS

P. Geneva, K. Eckenhoff, W. Lee, Y. Yang and G. Huang, "OpenVINS: A Research Platform for
Visual-Inertial Estimation," in *Proc. IEEE ICRA*, 2020, pp. 4666–4672.
PDF read: author copy, 7 pages (https://pgeneva.com/downloads/papers/Geneva2020ICRA.pdf).
Page numbers below are PDF pages 1–7.

| Field | Answer |
|---|---|
| Problem addressed | Open-source visual-inertial navigation (VINS) codebases are hard to extend: they have hard-coded assumptions, little documentation and no evaluation tools. This makes it hard for researchers to build on the state of the art (p. 1). The paper presents an extensible, documented EKF-based VINS platform with a simulator and an evaluation toolbox. |
| Method, in 4 to 6 steps | **S1** State definition: current IMU state (orientation, position, velocity, gyro and accel biases; 15 DoF), a sliding window of *c* cloned past IMU poses, up to *m* SLAM landmarks, and calibration states (camera–IMU extrinsics, camera intrinsics, camera–IMU time offset) (p. 2, Eqs. 1–5). <br>**S2** Propagation: IMU readings integrate the state forward; covariance propagates as P = ΦPΦᵀ + Q (p. 2, Eqs. 7–9). <br>**S3** Visual front-end: sparse features are tracked frame-to-frame (KLT or descriptors) by OpenCV-based tracking in `ov_core` (p. 1, p. 6). <br>**S4** MSCKF update: features tracked across the clone window are triangulated, and their Jacobians are projected onto the left nullspace of the feature Jacobian. This gives an on-manifold EKF update without the feature in the state (p. 2–3, Eqs. 10–17, 19). <br>**S5** SLAM landmarks: long-lived features are initialised into the state by delayed QR/Givens initialisation, updated over time and marginalised when lost. First-Estimates Jacobians (FEJ) keep the filter consistent (p. 3, Eqs. 18–22; p. 4). <br>**S6** Online calibration: camera intrinsics, extrinsics and the time offset (It = Ct + CtI) are co-estimated through the same measurement Jacobians (p. 3, Eq. 27). |
| Sensors and datasets | One or more cameras plus an IMU (monocular and stereo evaluated). Datasets: the authors' visual-inertial simulator (10 Hz camera, 400 Hz IMU with ADIS16448 noise, p. 4) and the EuRoC MAV Vicon-room sequences V1_01–V2_02 (20 Hz stereo, 200 Hz ADIS16448 IMU, p. 5). V2_03 is excluded. |
| Metric | Absolute trajectory error, ATE (deg / m), and NEES in simulation (Table I, p. 5). Ten-run-mean ATE on EuRoC (Table II, p. 6). RPE over 8–48 m segments (Table III, p. 6). Processing speed as a multiple of real time (p. 6). |
| Main result, with its table and page | Table II, p. 6, EuRoC **V1_01_easy**: stereo ov_slam 0.856° / **0.061 m**; stereo ov_vio 0.905° / 0.061 m; mono ov_slam 0.699° / 0.058 m; mono ov_vio 0.642° / 0.076 m. Average over five sequences: stereo ov_slam 1.552° / 0.054 m, mono ov_slam 1.445° / 0.079 m. Mono OpenVINS has the best RPE of the monocular methods; stereo OpenVINS is second to Basalt (Table III, p. 6). Speed on V1_01: 2.7× / 4.3× real time for mono SLAM / VIO and 1.2× / 1.9× for stereo SLAM / VIO, single-threaded on an Intel Xeon E3-1505M v6 at 3.0 GHz (p. 6). |
| One limitation the authors state | "While we did not evaluate per-frame timing rigorously, we found that Basalt outperformed all other algorithms, with our proposed method being limited by the visual-frontend implementation from OpenCV and SLAM feature update equally" (p. 6). |
| Read in full: yes | |

## Notes relevant to the replication

* The authors **recomputed the V1_01_easy ground truth** because the original had incorrect
  orientations (p. 5). The corrected file is `ov_data/euroc_mav/V1_01_easy.csv` in the repo; the
  original is kept as `V1_01_easy_original.csv`. Use the corrected one.
* All methods were run **ten times per sequence** and averaged, because the visual front-end is not
  deterministic (p. 5). A single run will scatter around that mean.
* Only the VIO output is evaluated; no loop closure (p. 6). The OpenVINS ROS 2 node is also pure
  odometry.
* The paper describes the 2020 code (v2.0 era). The current `master` (2025.11.30) adds static/dynamic
  initialisation, IMU intrinsic calibration options and changed defaults. This is one expected
  source of difference from the paper.
