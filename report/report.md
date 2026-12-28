# Replicating OpenVINS on EuRoC V1_01_easy and Comparing It with cuVSLAM

**Bonus parts attempted:** Part 5 (handheld camera, Appendix A) and Part 6 (additional analysis, Appendix B)

| | |
|---|---|
| **Author** | Efrata Melese, UGR/6776/16 |
| **Course** | Introduction to Robotics and Intelligent Systems, Addis Ababa University |
| **Combination** | 16: cuVSLAM (Korovko et al., 2025) [1] and OpenVINS (Geneva et al., 2020) [2] |
| **Date** | 28 December 2026 |

## Videos and links

| Item | Link |
|---|---|
| Main repository (Parts 1 to 4 and 6) | <https://github.com/Efrata-Habte/openvins-replication-final> |
| Handheld experiment repository (Part 5) | <https://github.com/Efrata-Habte/Openvins-handheld> |
| Video: two-camera run in RViz (Section 5.1) | [Google Drive](https://drive.google.com/file/d/1jp28h2IhC4RRQ8_qdxm3unzx7CIKEaBv/view) |
| Video: handheld run in RViz (Appendix A) | [Google Drive](https://drive.google.com/file/d/1HAmiPPO2pjKbm1Ks4cLUFpmszMLgOftP/view) |
| Video: recording the handheld walk (Appendix A) | [Google Drive](https://drive.google.com/file/d/1n5YTse5xxdKpUuo3yK_t_lhdzXddK8jO/view) |
| Video: one-camera run in RViz (Appendix B) | [Google Drive](https://drive.google.com/file/d/1n6Gkexcj63-xcSX5WJrZkKPBb5JpZK_5/view) |

## Abstract

Odometry systems estimate how a robot moves, and their error grows with distance. This report studies two visual-inertial methods, cuVSLAM and OpenVINS, and replicates OpenVINS in ROS 2 Jazzy on the EuRoC sequence V1_01_easy. With the released code, the absolute trajectory error (ATE) was 0.108 to 0.190 m in four runs, against 0.061 m in the paper, and a fifth run diverged. The cause was lost IMU data: about 30% of the updates went missing. With a longer message queue the ATE fell to 0.044 m and 0.58 deg, and repeated runs gave identical results. With one camera the ATE was 0.053 m. In a handheld experiment with a phone, the end-point error was 1.26 m over a 62.1 m loop. In the published results, OpenVINS is more accurate than cuVSLAM odometry on EuRoC, while cuVSLAM is much faster because it uses a GPU.

## 1. Introduction

A robot has to know how it has moved before it can build a map or follow a path. Wheel encoders give a first estimate, but small errors add up with every meter, and a drone has no wheels at all. Visual-inertial odometry solves the same problem with a camera and an inertial measurement unit (IMU). It still drifts, but usually much more slowly.

This report looks at two such systems. OpenVINS [2] is an open research platform based on a Kalman filter that runs on an ordinary CPU. cuVSLAM [1] is NVIDIA's library, which moves most of the work to a GPU. I replicated OpenVINS, because cuVSLAM needs an NVIDIA GPU and my laptop only has integrated Intel graphics. All cuVSLAM numbers here are therefore quoted from its paper.

Both papers use the EuRoC dataset [3], but cuVSLAM reports only an average over the sequences. There is no single sequence with a published result from both papers. I used V1_01_easy, which OpenVINS reports.

Section 2 explains how visual and lidar odometry work, and Section 3 summarizes the two papers. Sections 4 and 5 give my setup and results. Section 6 compares them with the paper and compares the two methods, and Section 7 concludes. Appendix A describes a handheld experiment with a phone, and Appendix B examines OpenVINS with one camera.

## 2. Background

### 2.1 Visual odometry

Visual odometry estimates motion from how the image changes between frames [4]. The system first detects points that are easy to recognize, such as corners, and spreads them over the image. It then tracks them into the next frame, often with Lucas-Kanade optical flow, and removes bad matches with a geometric check. With two calibrated cameras, the depth of a point follows from its shift between the left and right images. With one camera, the point has to be seen from several positions. Finally, the system finds the camera motion that best explains where the points appear, by minimizing the reprojection error. This is done with an optimizer, as in cuVSLAM, or a filter, as in OpenVINS.

Each motion estimate is added to the previous one, so errors accumulate. They come from tracking noise, wrong matches, imperfect calibration and uncertain depth for distant points. Heading drifts most noticeably, since a small heading error grows into a large position error over distance. A single camera also cannot measure scale, so its scale can drift too.

An IMU measures rotation rate and acceleration at a high rate, 200 Hz in EuRoC against 20 Hz for the cameras. It carries the estimate between frames and through short periods of blur. It also makes scale observable when the motion has enough acceleration, and gravity fixes roll and pitch. In return, the system must estimate the IMU biases, because integrating a biased signal drifts quickly.

**Failure case:** a camera facing a blank white wall. There are almost no corners to track, so the motion is poorly constrained. The IMU can cover a short gap, but its error soon grows.

### 2.2 Lidar odometry

A lidar measures distance directly, so its output is a 3D point cloud in real units. One sweep takes around 0.1 s, and the robot moves during that time. The first step is therefore deskewing, which moves every point to where it would have been at one common moment. The cloud is then downsampled and matched to the previous scan or, more often, to a local map of recent scans. Matching is usually a form of iterative closest point (ICP): pair each point with its nearest neighbor or local plane, compute the motion that reduces the distances, and repeat until it settles. KISS-ICP [5] shows that a simple version of this works well. The new scan is then added to the map.

Drift comes from small registration errors that build up from scan to scan. Causes include range noise, wrong pairs, poor deskewing, moving objects such as cars and people, and sparse points far from the sensor. Matching against a local map reduces drift but does not remove it. Scale is not a problem, because distances are measured.

The IMU helps in two ways. It describes the motion within a sweep, which improves deskewing, and it gives ICP a good starting guess. The second matters in fast turns, where a bad guess can make ICP settle on the wrong answer. FAST-LIO2 [6] goes further and fuses the lidar and IMU in one filter.

**Failure case:** a long, smooth corridor. The walls look the same as the robot moves forward, so scans fit equally well at many positions along it. Sideways motion and rotation are well constrained, but forward motion is not, and the estimate can slip along the corridor.

The two sensors fail in different places. A camera needs texture and light, while a lidar needs geometry.

## 3. The two papers

Tables 1 and 2 summarize the problem, method, evaluation and limitations of each paper.

### 3.1 cuVSLAM [1]

Table 1. Summary of the cuVSLAM paper. Page numbers refer to [1].

| Field | Answer |
|---|---|
| Problem addressed | Robots need accurate real-time visual SLAM on small edge computers. Existing systems struggle with speed, support few camera setups and do not use GPU acceleration (p. 1). |
| Method | 1. Select strong corners evenly over an image grid. 2. Track them with pyramidal Lucas-Kanade and reject poor matches. 3. Triangulate landmarks at keyframes and solve each frame's pose by minimizing reprojection error. 4. Refine the local map with GPU bundle adjustment. 5. In inertial mode, estimate gravity and biases and add IMU preintegration factors. 6. In SLAM mode, detect loops and optimize a pose graph (pp. 3–8). |
| Sensors and datasets | 1 to 32 cameras, with optional IMU and depth. EuRoC, KITTI, TUM-VI, TUM RGB-D, ICL-NUIM, AR-table, TartanAir V2, TartanGround and NVIDIA's own R2B (p. 9). |
| Metric | Average relative translation error (%), average rotation error (deg) and RMSE APE (m) after alignment with scale correction (p. 9). |
| Main result | Table 2, p. 9: on EuRoC, stereo-inertial odometry has an APE of 0.19 m, or 0.13 m with SLAM. Stereo has 0.13 m and 0.054 m. Table 1, p. 8: a stereo-inertial call takes 1.3 ms on an RTX 4090 and 3.8 ms on a Jetson AGX Orin. |
| Stated limitation | With a single camera, tracking lasts only briefly in feature-poor places and typically depends on an IMU or depth sensor (p. 12). |

### 3.2 OpenVINS [2]

Table 2. Summary of the OpenVINS paper. Page numbers refer to [2].

| Field | Answer |
|---|---|
| Problem addressed | Open visual-inertial code was hard to extend, with fixed assumptions, little documentation and no evaluation tools (p. 1). |
| Method | 1. Keep the IMU state, a sliding window of past poses, some landmarks and the calibration in one filter state. 2. Propagate it with IMU data. 3. Track sparse features between images. 4. Update with short-lived features using the MSCKF method, without storing them in the state. 5. Keep long-lived features in the state as SLAM landmarks. 6. Refine camera calibration and time offset online (pp. 1–4). |
| Sensors and datasets | One or more cameras and an IMU. The authors' simulator and the EuRoC Vicon room sequences, without V2_03 (pp. 4–5). |
| Metric | ATE (deg and m), averaged over ten runs, RPE over 8 to 48 m segments, and NEES in simulation (pp. 5–6). |
| Main result | Table II, p. 6: on V1_01_easy, stereo with SLAM features has an ATE of 0.856 deg and 0.061 m. The average over five sequences is 1.552 deg and 0.054 m. |
| Stated limitation | Basalt ran faster. The authors say their speed is limited by the OpenCV front end and the SLAM feature update (p. 6). |

## 4. Experimental setup

### 4.1 Hardware and software

Table 3 lists the computer and software used for every run in this report.

Table 3. Hardware and software.

| Item | Value |
|---|---|
| CPU | Intel Core i5-1334U, 12 threads |
| Memory | 15.65 GiB in the laptop, 5.8 GiB available to WSL |
| GPU | Intel UHD Graphics (not used by OpenVINS) |
| System | Ubuntu 24.04.5 in WSL 2 on Windows 11, with ROS 2 Jazzy |
| Code | github.com/rpng/open_vins, commit `69488123ed` (30 November 2025), with two small patches |
| Libraries | OpenCV 4.6.0, Eigen 3.4.0, Ceres 2.2.0, gcc 13.3.0 |
| Evaluation | evo 1.38.3 [7] |

### 4.2 Dataset

EuRoC V1_01_easy was recorded by a drone in a room with a Vicon motion capture system. The bag has 2,912 images from each of two cameras and 29,120 IMU readings over 147 s. I converted it from ROS 1 to ROS 2 format. For ground truth I used the corrected file that comes with OpenVINS, because the authors found wrong orientations in the original (p. 5).

### 4.3 Parameters and procedure

All estimator parameters stay at the defaults of the `euroc_mav` configuration: two cameras with stereo tracking, 200 points per camera, 11 poses in the window and up to 50 SLAM landmarks. The one behavior I changed is the IMU message queue, described below.

Each run plays the bag at normal speed and records the estimated pose. The trajectory is aligned to the ground truth with rotation and translation only, without scale. The paper averages ten runs to even out randomness in the visual front end. I ran the released code five times, the version with the longer IMU queue four times, and the one-camera version three times. The runs with the longer queue gave exactly the same trajectory each time. OpenVINS sets a fixed random seed, so once no data is lost there is nothing left to vary, and more repeats would not add information.

ATE is the RMSE of the position or rotation error after alignment. RPE is the RMSE of the motion error over segments of 8 to 48 m, the lengths used in the paper, and over 20 frames (about 1 s).

### 4.4 Problems and solutions

Table 4 lists the problems met during the replication, how each was diagnosed and how it was solved.

Table 4. Problems and solutions.

| Problem | Diagnosis | Solution |
|---|---|---|
| Build stopped: `image_transport.h` not found | ROS 2 Jazzy provides this header, and two others, only as `.hpp` | Changed four include lines (`openvins-jazzy-headers.patch`) |
| First run had an ATE of 0.184 m, three times the paper's | Only 19,636 of 27,990 expected IMU updates were recorded, with no gaps in the bag. The IMU queue holds 5 messages, or 25 ms, and probably overflows while an image is processed | Reliable queue of 2,000 messages (`openvins-imu-queue.patch`). The next run had all updates and an ATE of 0.044 m |
| Benchmark script never ended | The recorder was still running, because background jobs in a script ignore the interrupt signal | Turned on job control with `set -m` |
| Evaluation stopped before plotting | evo has no unit for seconds | Used 20 frames, about 1 s |
| Dataset download stalled | File size stopped growing while the program kept running | Added a timeout that resumes the download; checksum verified |

The loss of IMU data was the most important problem. Nothing crashed and the trajectory looked reasonable, so only the comparison with the paper showed that something was wrong.

## 5. Results

### 5.1 RViz visualization

Figure 1 shows the recorded stereo run in RViz.

![Stereo run in RViz](figures/rviz_stereo.png)

Figure 1. The stereo run in RViz at the end of playback. The green line is the estimated path, and the panel at the lower left shows the features tracked in both cameras. Recording: [screen recording on Google Drive](https://drive.google.com/file/d/1jp28h2IhC4RRQ8_qdxm3unzx7CIKEaBv/view).

The ATE of this recorded run is 0.046 m, slightly higher than the 0.044 m in Table 5. RViz and the screen recorder were running at the same time, which raised the average time per frame from 17 ms to 53 ms. That is more than the 50 ms between images, so OpenVINS skipped some of them. The results below come from runs without RViz.

### 5.2 Trajectory and absolute error

Figure 2 shows the estimate with the longer IMU queue against the ground truth. The two paths stay close for the whole flight, which is about 58 m long. The largest position error is 0.093 m. OpenVINS starts about 5 s into the ground truth, because it first waits for enough motion to initialize. Table 5 gives the ATE of every configuration.

![Trajectory](figures/trajectory.png)

Figure 2. OpenVINS (stereo, longer IMU queue) against ground truth, after alignment.

Table 5. ATE on V1_01_easy. The first row gives the mean and range of runs 1, 2, 3 and 5.

| Configuration | Runs | ATE position (m) | ATE rotation (deg) | IMU updates lost |
|---|---|---|---|---|
| Released code, stereo | 4 | 0.160 (0.108 to 0.190) | 3.56 (2.04 to 4.80) | 30 to 31% |
| Released code, stereo, run 4 | 1 | 630 (diverged) | 46.0 | 33% |
| Longer IMU queue, stereo | 4 | **0.044** (all runs) | **0.583** (all runs) | 0 |
| Paper, stereo with SLAM features [2] | 10 | 0.061 (mean) | 0.856 (mean) | not reported |

The released code gave a different result every time, and run 4 lost track completely after about 42 s. Other programs were also running on the computer during run 4, so I report it separately and leave it out of the mean.

Figure 3 shows where run 1 goes wrong. Its error is higher almost everywhere and has two sudden peaks, near 105 s and at the end. The first peak follows the longest gap in its IMU updates, 80 ms at 102.5 s. With the longer queue the error never exceeds 0.1 m.

![Error over time](figures/error_over_time.png)

Figure 3. Position error over time with the original and the longer IMU queue.

### 5.3 Relative error

Table 6 and Figure 4 give the relative error over segments of increasing length.

Table 6. RPE of the stereo run with the longer queue. The paper's values (Table III) cover five sequences together, so they are a reference and not a direct comparison.

| Segment | 8 m | 16 m | 24 m | 32 m | 40 m | 48 m |
|---|---|---|---|---|---|---|
| Translation RMSE (m) | 0.060 | 0.066 | 0.066 | 0.083 | 0.090 | 0.102 |
| Rotation RMSE (deg) | 0.586 | 0.693 | 0.717 | 0.637 | 0.653 | 0.858 |
| Paper, translation (m) | 0.069 | 0.080 | 0.087 | 0.087 | 0.098 | 0.105 |
| Paper, rotation (deg) | 0.685 | 0.876 | 1.064 | 1.169 | 1.275 | 1.488 |

Over 20 frames, about 1 s, the translation RPE is 0.013 m. The error grows slowly with distance, from 0.060 m over 8 m to 0.102 m over 48 m. This is the drift described in Section 2.

![RPE by segment length](figures/rpe_segments.png)

Figure 4. RPE by segment length for the three configurations.

OpenVINS needed 17.4 ms per stereo frame on average, well within the 50 ms between frames at 20 Hz.

## 6. Discussion

### 6.1 Comparison with the paper

With the released code my error was about two to three times the paper's, and with the longer queue it is slightly lower. Both differences need an explanation.

**Why the released code did worse.** OpenVINS uses the IMU to predict its motion between images. In my first run, 8,354 of 27,990 expected IMU updates were missing, and the other runs of the released code lost a similar share. The queue for incoming IMU messages holds only five, which is 25 ms of data. Processing one stereo frame took about 16 ms on average but up to 90 ms, so the most likely explanation is that messages arrive while the program is busy and are discarded. Changing only the queue removed the loss and cut the mean error from 0.160 m to 0.044 m. It also explains why the results varied: which messages are lost depends on what the computer is doing at that moment. Run 4 lost the most, 33%, and diverged. The images were not the problem, since no gaps appeared in the output. The paper does not say how its data was fed to the program, but its results do not suggest a loss like this.

**Why the corrected result differs from 0.061 m.** There are three likely reasons, which I did not test separately:

1. **Newer code.** The paper describes the 2020 version. I used a version from November 2025, after five years of changes to the code and its default settings.
2. **Different software and computer.** Library versions such as OpenCV affect which features are found and tracked, and that changes the estimate slightly.
3. **One value against an average.** The paper gives the mean of ten varying runs. My runs all gave the same value, which could fall on either side of such a mean.

The evaluation method is not the reason. I repeated the evaluation with the authors' own tool, `ov_eval`, and it also gave 0.044 m and 0.583 deg. The choice of ground truth does matter. The original EuRoC file for this sequence has incorrect orientations, which is why I used the corrected one.

The difference of 0.017 m is small, and this is one easy sequence. It does not show that the new version is better in general. It does show that the paper's accuracy on this sequence can be reproduced on this computer once no IMU data is lost.

### 6.2 Comparison of the two methods

Table 7 compares the two methods using the published results and my own run.

Table 7. Comparison of the two methods [1], [2].

| | OpenVINS | cuVSLAM |
|---|---|---|
| Sensors | One or more cameras and an IMU (required) | 1 to 32 cameras; IMU and depth optional |
| Approach | Kalman filter (MSCKF) with SLAM landmarks | Keyframes and bundle adjustment, with optional loop closing |
| Dataset compared | EuRoC, five Vicon room sequences, no V2_03 | EuRoC average; V2_03 only in stereo-inertial mode |
| Error in the paper | 0.054 m, stereo-inertial average | Odometry: 0.19 m stereo-inertial, 0.13 m stereo. With loop closing: 0.13 m and 0.054 m |
| Error, my run | 0.044 m on V1_01_easy | Not run (no NVIDIA GPU) |
| Alignment | No scale correction in my evaluation | With scale correction |
| Runtime | Paper: 1.2 times real time, single thread. Mine: 17.4 ms per frame | 1.3 ms per call on an RTX 4090, 3.8 ms on a Jetson AGX Orin (stereo-inertial) |
| Hardware | Ordinary CPU | NVIDIA GPU |
| Failure cases | Lost IMU messages (my runs, one diverged); wrong calibration without online correction (508.7 m error in simulation) | Few visual features with a single camera; mono-depth at 720p overloads the Jetson |

On the most similar published results, stereo-inertial odometry on EuRoC, OpenVINS is more accurate: 0.054 m against 0.19 m. The main reason is probably how each method uses past information. OpenVINS keeps a window of past poses, long-lived landmarks and the camera calibration in one filter state, together with their uncertainty, so every image can correct all of them. It also refines the calibration during the run, which the paper shows to be important when the initial calibration is poor. cuVSLAM estimates each new pose from the two latest states and a prior, and refines the local map separately in the background, which favors speed. Its own table supports the idea that the inertial mode is not its strongest: stereo without an IMU has a lower error than stereo with one, although the first excludes the difficult sequence V2_03. The comparison is not exact, because the sequence sets differ and cuVSLAM's error is computed after scale correction. That correction can only lower the position error, so it does not explain why cuVSLAM's error is higher.

cuVSLAM is faster, and with loop closing its stereo mode also reaches 0.054 m. For a drone with a small CPU and an IMU I would choose OpenVINS. For a robot with an NVIDIA computer and several cameras, or one that returns to the same places, I would choose cuVSLAM.

## 7. Conclusion

I replicated OpenVINS on EuRoC V1_01_easy and reached an ATE of 0.044 m and 0.58 deg, close to the paper's 0.061 m and 0.856 deg. The released ROS 2 code did not reach this on my computer until I fixed the loss of IMU messages. That loss made the error two to three times larger without any warning, and in one run the estimate diverged. The main lesson is that real-time data handling can matter as much as the algorithm, and that comparing with ground truth is the only way to notice such a problem. In the published results OpenVINS is the more accurate odometry on EuRoC, while cuVSLAM is faster and supports more cameras, but needs an NVIDIA GPU.

## References

[1] A. Korovko *et al.*, "cuVSLAM: CUDA accelerated visual odometry and mapping," arXiv:2506.04359, 2025.

[2] P. Geneva, K. Eckenhoff, W. Lee, Y. Yang, and G. Huang, "OpenVINS: A research platform for visual-inertial estimation," in *Proc. IEEE Int. Conf. Robot. Autom. (ICRA)*, 2020, pp. 4666–4672.

[3] M. Burri *et al.*, "The EuRoC micro aerial vehicle datasets," *Int. J. Robot. Res.*, vol. 35, no. 10, pp. 1157–1163, 2016.

[4] D. Scaramuzza and F. Fraundorfer, "Visual odometry [Tutorial]," *IEEE Robot. Autom. Mag.*, vol. 18, no. 4, pp. 80–92, 2011.

[5] I. Vizzo *et al.*, "KISS-ICP: In defense of point-to-point ICP – simple, accurate, and robust registration if done the right way," *IEEE Robot. Autom. Lett.*, vol. 8, no. 2, pp. 1029–1036, 2023.

[6] W. Xu, Y. Cai, D. He, J. Lin, and F. Zhang, "FAST-LIO2: Fast direct LiDAR-inertial odometry," *IEEE Trans. Robot.*, vol. 38, no. 4, pp. 2053–2073, 2022.

[7] M. Grupp, "evo: Python package for the evaluation of odometry and SLAM," 2017. [Online]. Available: https://github.com/MichaelGrupp/evo

## Appendix A: Handheld camera experiment

This part was done in a pair by Efrata Melese and Zeamanuel Mebit. Our code, configuration, estimated trajectory and plots are in a [shared repository](https://github.com/Efrata-Habte/Openvins-handheld). There is a [video of the run in RViz](https://drive.google.com/file/d/1HAmiPPO2pjKbm1Ks4cLUFpmszMLgOftP/view) and a [video of Zeamanuel recording the walk](https://drive.google.com/file/d/1n5YTse5xxdKpUuo3yK_t_lhdzXddK8jO/view).

**Setup.** We recorded a walk along the first-floor corridor of the NB building with an iPhone 11 and the Spectacular Rec app, which saves the video together with the phone's IMU data. We marked the starting point with an X on a sheet of paper on the floor, walked the loop, and came back to the X. The first and last video frames both show it. The recording lasts 85 s, with 1920x1440 images at 30 Hz and IMU data at 100 Hz. We converted it to a ROS 2 bag with every second image (15 Hz), reduced to 640x480. OpenVINS ran with one camera and the phone's IMU, on the computer and OpenVINS version of Section 4. Table A1 lists the changed parameters.

Table A1. Parameters changed from the `euroc_mav` configuration. The IMU noise values come from the RealSense T265 configuration included with OpenVINS. We did not measure them on the phone.

| Parameter | Default | Used | Reason |
|---|---|---|---|
| `use_stereo`, `max_cameras` | true, 2 | false, 1 | The recording has one camera |
| Camera intrinsics and extrinsics | EuRoC | From the app | Different camera |
| `init_dyn_use` | false | true | The phone was already moving at the start |
| `init_imu_thresh` | 1.5 | 0.5 | Less motion needed to start |
| `init_dyn_mle_max_time` | 0.05 s | 1.0 s | Start-up was unreliable (Table A3) |
| Accelerometer noise, random walk | 0.002, 0.003 | 0.00732, 0.00067 | Consumer-grade IMU |
| Gyroscope noise, random walk | 0.00017, 0.0000194 | 0.000542, 0.0000117 | Consumer-grade IMU |
| IMU `update_rate` | 200 Hz | 100 Hz | Rate of the phone's IMU |

**Calibration.** We filmed a chessboard with 9x6 inner corners on a laptop screen, using the same phone and app, and calibrated the camera with OpenCV. The app also stores the intrinsic parameters reported by the phone. Table A2 gives both sets.

Table A2. Camera intrinsic parameters. The reprojection error of our calibration was 0.27 px at full resolution.

| Parameters at 640x480 | fx (px) | fy (px) | cx (px) | cy (px) | Distortion k1, k2, p1, p2 |
|---|---|---|---|---|---|
| Our chessboard calibration | 548.6 | 548.8 | 322.8 | 240.9 | 0.310, -1.527, 0.002, 0.002 |
| Phone app, used in the run | 497.2 | 497.2 | 320.3 | 238.1 | 0, 0, 0, 0 |

The two focal lengths differ by about 10%. The low reprojection error does not prove that our value is right: with the focal length fixed to the app's value, the same images still fit to 0.34 px. The board was tilted by only about 12 degrees on average and stayed near the middle of the image, which makes focal length, distance and distortion hard to separate. In four short test runs with the chessboard values, one lost tracking. We therefore started from the app's values and let OpenVINS refine them while running.

**Result.** Figures A1 and A2 show the estimated path. It is 62.1 m long and has the shape of a closed loop. The distance between its first and last pose is **1.26 m, or 2.0% of the path**. Almost all of it is horizontal (1.25 m), and the height differs by only 0.08 m.

![Handheld run in RViz](figures/handheld_rviz.png)

Figure A1. The handheld run in RViz at the end of the loop. The green line is the estimated path and the grid squares are 1 m. The camera image at the lower left shows the X at the starting point.

![Estimated handheld trajectory from above](figures/handheld_trajectory.png)

Figure A2. The estimated path from above. It starts at (0, 0), and the gap to the other end is the end-point error.

This number has two weaknesses. First, OpenVINS needed 2.4 s to initialize, and the phone was already moving by then, so the first pose is a short distance away from the X. The 1.26 m includes that distance as well as the drift. Second, the result changes between runs, because the moment of initialization depends on the load of the computer. Eight full runs with the same settings gave errors from 1.2 m to 2.5 m, or about 2% to 4%.

**What worked.** With the final settings the filter initialized while the phone was moving and tracked the whole walk. The path length is plausible even though one camera cannot measure scale, because the accelerometer provides it. The height stayed almost constant because gravity gives the filter a fixed vertical direction, so roll and pitch do not drift freely.

**What failed.** The loop does not close. Position and heading have no absolute reference in visual-inertial odometry, so small errors add up along the path (Section 2), and a small heading error is enough to move the end of a long walk sideways. OpenVINS did not recognize the X when we returned, because it is odometry without loop closure. These conditions probably made the drift worse, although we did not test them one by one:

- The walkway was tight. Walls and furniture were close to the camera and left the image quickly, and we had to turn sharply, at up to about 80 degrees per second.
- The phone jerked a little while we walked, which blurs images and makes features harder to track.
- The floor is shiny, with plain tiles. It offers few good corners, and reflections move differently from the floor.
- The distance between the camera and the IMU was set to zero, as the app reports it. The real distance is small but not zero.

**Problems and solutions.** Table A3 lists the problems we met.

Table A3. Problems in the handheld experiment.

| Problem | Diagnosis | Solution |
|---|---|---|
| OpenVINS never started and gave no poses | The log said "platform moving too much". The default initialization needs the phone to stand still first | Turned on dynamic initialization (`init_dyn_use`) |
| In some runs the path shot off in a nearly straight line, up to kilometers away | 3 of 18 repeated runs failed, always just after start-up. The starting moment varied, and the solver sometimes hit its 0.05 s limit | Raised the limit to 1 s and used consumer-grade IMU noise. None of the next 22 runs failed |
| `rec_to_bag.py` crashed on ROS 2 Jazzy | It was written for Humble, and Jazzy's bag library needs an extra topic number | The script now detects the version |
| A stopped OpenVINS kept running into the next run | The process ignored the normal stop signal | The run scripts now force it to stop |
| Chessboard focal length 10% above the app's | Little tilt, and the board only near the image center | Not solved. We used the app's values and report both |

The start-up problem is reduced but may not be completely removed. If we repeated this, we would stand still over the X for a few seconds at the start and end, hold the phone more steadily, tilt the chessboard more, and measure the phone's IMU noise.

## Appendix B: One camera instead of two

**Question.** How much accuracy does OpenVINS lose on V1_01_easy when it uses only one camera?

**Setup.** Everything is the same as in Section 4, including the longer IMU queue, except for two parameters: `max_cameras` changed from 2 to 1 and `use_stereo` from true to false. I ran it three times, and all three runs gave the same trajectory. Table B1 gives the results, and Figure B1 shows the run in RViz.

Table B1. Two cameras against one on V1_01_easy. A dash means the paper gives no value for this sequence alone.

| Configuration | ATE position (m) | ATE rotation (deg) | RPE, 8 m (m) | RPE, 48 m (m) | Time per frame (ms) |
|---|---|---|---|---|---|
| Two cameras | 0.044 | 0.583 | 0.060 | 0.102 | 17.4 |
| One camera | 0.053 | 0.539 | 0.071 | 0.088 | 13.2 |
| Paper, two cameras | 0.061 | 0.856 | – | – | – |
| Paper, one camera | 0.058 | 0.699 | – | – | – |

![One-camera run in RViz](figures/rviz_one_camera.png)

Figure B1. The one-camera run in RViz. The green line is the estimated path, and the panel at the lower left shows the features tracked in the single camera. Recording: [screen recording on Google Drive](https://drive.google.com/file/d/1n6Gkexcj63-xcSX5WJrZkKPBb5JpZK_5/view).

**Interpretation.** With one camera the position error rises by 0.009 m, or about 20%, and each frame takes about 24% less time. This is expected. Two cameras a known distance apart give depth directly, while one camera has to move before it can triangulate a point. The loss is small because the IMU provides scale and this flight has plenty of motion.

Two cameras are not better in every number. Rotation error is slightly lower with one camera, and so is the RPE over 48 m. The paper shows something similar on this sequence, where one camera is slightly ahead in both position and rotation. Its average over five sequences shows the benefit of stereo more clearly: 0.054 m against 0.079 m. On an easy sequence like this one the difference is too small to draw a general conclusion.

One camera would therefore be a reasonable choice for a robot with limited computing power. I would expect a larger loss during slow or constant-speed motion, where the IMU gives less information about scale, but I did not test that.
