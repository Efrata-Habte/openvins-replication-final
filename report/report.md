# Replicating OpenVINS on EuRoC V1_01_easy and Comparing It with cuVSLAM

**Name:** Efrata Melese  **ID:** UGR/6776/16  **Date:** 28 December 2026

**Course:** Introduction to Robotics and Intelligent Systems, Addis Ababa University

**Combination 16:** cuVSLAM (Korovko et al., 2025) [1] and OpenVINS (Geneva et al., 2020) [2]

**Repository:** https://github.com/Efrata-Habte/openvins-replication-final

## Abstract

TODO: 100 to 150 words, written once the results are final.

## 1. Introduction

A robot has to know how it has moved before it can build a map or follow a path. Wheel encoders give a first estimate, but small errors add up with every metre, and a drone has no wheels at all. Visual-inertial odometry solves the same problem with a camera and an inertial measurement unit (IMU). It still drifts, but usually much more slowly.

This report looks at two such systems. OpenVINS [2] is an open research platform based on a Kalman filter that runs on an ordinary CPU. cuVSLAM [1] is NVIDIA's library, which moves most of the work to a GPU. I replicated OpenVINS, because cuVSLAM needs an NVIDIA GPU and my laptop only has integrated Intel graphics. All cuVSLAM numbers here are therefore quoted from its paper.

Both papers use the EuRoC dataset [3], but cuVSLAM reports only an average over the sequences. There is no single sequence with a published result from both papers. I used V1_01_easy, which OpenVINS reports.

Section 2 explains how visual and lidar odometry work, and Section 3 summarises the two papers. Sections 4 and 5 give my setup and results. Section 6 compares them with the paper and compares the two methods.

## 2. Background

### 2.1 Visual odometry

Visual odometry estimates motion from how the image changes between frames [4]. The system first detects points that are easy to recognise, such as corners, and spreads them over the image. It then tracks them into the next frame, often with Lucas-Kanade optical flow, and removes bad matches with a geometric check. With two calibrated cameras, the depth of a point follows from its shift between the left and right images. With one camera, the point has to be seen from several positions. Finally, the system finds the camera motion that best explains where the points appear, by minimising the reprojection error. This is done with an optimiser, as in cuVSLAM, or a filter, as in OpenVINS.

Each motion estimate is added to the previous one, so errors accumulate. They come from tracking noise, wrong matches, imperfect calibration and uncertain depth for distant points. Heading drifts most noticeably, since a small heading error grows into a large position error over distance. A single camera also cannot measure scale, so its scale can drift too.

An IMU measures rotation rate and acceleration at a high rate, 200 Hz in EuRoC against 20 Hz for the cameras. It carries the estimate between frames and through short periods of blur. It also makes scale observable when the motion has enough acceleration, and gravity fixes roll and pitch. In return, the system must estimate the IMU biases, because integrating a biased signal drifts quickly.

**Failure case:** a camera facing a blank white wall. There are almost no corners to track, so the motion is poorly constrained. The IMU can cover a short gap, but its error soon grows.

### 2.2 Lidar odometry

A lidar measures distance directly, so its output is a 3D point cloud in real units. One sweep takes around 0.1 s, and the robot moves during that time. The first step is therefore deskewing, which moves every point to where it would have been at one common moment. The cloud is then downsampled and matched to the previous scan or, more often, to a local map of recent scans. Matching is usually a form of iterative closest point (ICP): pair each point with its nearest neighbour or local plane, compute the motion that reduces the distances, and repeat until it settles. KISS-ICP [5] shows that a simple version of this works well. The new scan is then added to the map.

Drift comes from small registration errors that build up from scan to scan. Causes include range noise, wrong pairs, poor deskewing, moving objects such as cars and people, and sparse points far from the sensor. Matching against a local map reduces drift but does not remove it. Scale is not a problem, because distances are measured.

The IMU helps in two ways. It describes the motion within a sweep, which improves deskewing, and it gives ICP a good starting guess. The second matters in fast turns, where a bad guess can make ICP settle on the wrong answer. FAST-LIO2 [6] goes further and fuses the lidar and IMU in one filter.

**Failure case:** a long, smooth corridor. The walls look the same as the robot moves forward, so scans fit equally well at many positions along it. Sideways motion and rotation are well constrained, but forward motion is not, and the estimate can slip along the corridor.

The two sensors fail in different places. A camera needs texture and light, while a lidar needs geometry.

## 3. The two papers

### 3.1 cuVSLAM [1]

| Field | Answer |
|---|---|
| Problem addressed | Robots need accurate real-time visual SLAM on small edge computers. Existing systems struggle with speed, support few camera setups and do not use GPU acceleration (p. 1). |
| Method | 1. Select strong corners evenly over an image grid. 2. Track them with pyramidal Lucas-Kanade and reject poor matches. 3. Triangulate landmarks at keyframes and solve each frame's pose by minimising reprojection error. 4. Refine the local map with GPU bundle adjustment. 5. In inertial mode, estimate gravity and biases and add IMU preintegration factors. 6. In SLAM mode, detect loops and optimise a pose graph (pp. 3-8). |
| Sensors and datasets | 1 to 32 cameras, with optional IMU and depth. EuRoC, KITTI, TUM-VI, TUM RGB-D, ICL-NUIM, AR-table, TartanAir V2, TartanGround and NVIDIA's own R2B (p. 9). |
| Metric | Average relative translation error (%), average rotation error (deg) and RMSE APE (m) after alignment with scale correction (p. 9). |
| Main result | Table 2, p. 9: on EuRoC, stereo-inertial odometry has an APE of 0.19 m, or 0.13 m with SLAM. Stereo has 0.13 m and 0.054 m. Table 1, p. 8: a stereo-inertial call takes 1.3 ms on an RTX 4090 and 3.8 ms on a Jetson AGX Orin. |
| Stated limitation | With a single camera, tracking lasts only briefly in feature-poor places and typically depends on an IMU or depth sensor (p. 12). |

### 3.2 OpenVINS [2]

| Field | Answer |
|---|---|
| Problem addressed | Open visual-inertial code was hard to extend, with fixed assumptions, little documentation and no evaluation tools (p. 1). |
| Method | 1. Keep the IMU state, a sliding window of past poses, some landmarks and the calibration in one filter state. 2. Propagate it with IMU data. 3. Track sparse features between images. 4. Update with short-lived features using the MSCKF method, without storing them in the state. 5. Keep long-lived features in the state as SLAM landmarks. 6. Refine camera calibration and time offset online (pp. 1-4). |
| Sensors and datasets | One or more cameras and an IMU. The authors' simulator and the EuRoC Vicon room sequences, without V2_03 (pp. 4-5). |
| Metric | ATE (deg and m), averaged over ten runs, RPE over 8 to 48 m segments, and NEES in simulation (pp. 5-6). |
| Main result | Table II, p. 6: on V1_01_easy, stereo with SLAM features has an ATE of 0.856 deg and 0.061 m. The average over five sequences is 1.552 deg and 0.054 m. |
| Stated limitation | Basalt ran faster. The authors say their speed is limited by the OpenCV front end and the SLAM feature update (p. 6). |

## 4. Experimental setup

### 4.1 Hardware and software

| Item | Value |
|---|---|
| CPU | Intel Core i5-1334U, 12 threads |
| Memory | 15.65 GiB in the laptop, 5.8 GiB available to WSL |
| GPU | Intel UHD Graphics (not used by OpenVINS) |
| Operating system | Ubuntu 24.04.5 in WSL 2 on Windows 11 |
| ROS 2 | Jazzy |
| Code | github.com/rpng/open_vins, commit `69488123ed` (30 November 2025), with two small patches |
| Libraries | OpenCV 4.6.0, Eigen 3.4.0, Ceres 2.2.0, gcc 13.3.0 |
| Evaluation | evo 1.38.3 [7] |

### 4.2 Dataset

EuRoC V1_01_easy was recorded by a drone in a room with a Vicon motion capture system. The bag has 2,912 images from each of two cameras and 29,120 IMU readings over 147 s. I converted it from ROS 1 to ROS 2 format. For ground truth I used the corrected file that comes with OpenVINS, because the authors found wrong orientations in the original (p. 5).

### 4.3 Parameters and procedure

All estimator parameters stay at the defaults of the `euroc_mav` configuration: two cameras with stereo tracking, 200 points per camera, 11 poses in the window and up to 50 SLAM landmarks. The one behaviour I changed is the IMU message queue, described below.

Each run plays the bag at normal speed and records the estimated pose. The trajectory is aligned to the ground truth with rotation and translation only, without scale. The paper averages ten runs because its results varied. TODO: describe my repeats (runs with the longer queue gave identical trajectories, since OpenVINS fixes its random seed).

### 4.4 Problems and solutions

| Problem | Diagnosis | Solution |
|---|---|---|
| Build stopped: `image_transport.h` not found | ROS 2 Jazzy provides this header, and two others, only as `.hpp` | Changed four include lines (`openvins-jazzy-headers.patch`) |
| First run had an ATE of 0.184 m, three times the paper's | Only 19,636 of 27,990 expected IMU updates were recorded, with no gaps in the bag. The IMU queue holds 5 messages, or 25 ms, and probably overflows while an image is processed | Reliable queue of 2,000 messages (`openvins-imu-queue.patch`). The next run had all updates and an ATE of 0.044 m |
| Benchmark script never ended | The recorder was still running, because background jobs in a script ignore the interrupt signal | Turned on job control with `set -m` |
| Evaluation stopped before plotting | evo has no unit for seconds | Used 20 frames, about 1 s |
| Dataset download stalled | File size stopped growing while the program kept running | Added a timeout that resumes the download; checksum verified |

The IMU problem was the important one. Nothing crashed and the trajectory looked reasonable, so only the comparison with the paper showed that something was wrong.

## 5. Results

TODO: after the ten stereo runs.

## 6. Discussion

TODO: after the ten stereo runs.

## 7. Conclusion

TODO

## References

[1] A. Korovko *et al.*, "cuVSLAM: CUDA accelerated visual odometry and mapping," arXiv:2506.04359, 2025.

[2] P. Geneva, K. Eckenhoff, W. Lee, Y. Yang, and G. Huang, "OpenVINS: A research platform for visual-inertial estimation," in *Proc. IEEE Int. Conf. Robot. Autom. (ICRA)*, 2020, pp. 4666-4672.

[3] M. Burri *et al.*, "The EuRoC micro aerial vehicle datasets," *Int. J. Robot. Res.*, vol. 35, no. 10, pp. 1157-1163, 2016.

[4] D. Scaramuzza and F. Fraundorfer, "Visual odometry [Tutorial]," *IEEE Robot. Autom. Mag.*, vol. 18, no. 4, pp. 80-92, 2011.

[5] I. Vizzo *et al.*, "KISS-ICP: In defense of point-to-point ICP - simple, accurate, and robust registration if done the right way," *IEEE Robot. Autom. Lett.*, vol. 8, no. 2, pp. 1029-1036, 2023.

[6] W. Xu, Y. Cai, D. He, J. Lin, and F. Zhang, "FAST-LIO2: Fast direct LiDAR-inertial odometry," *IEEE Trans. Robot.*, vol. 38, no. 4, pp. 2053-2073, 2022.

[7] M. Grupp, "evo: Python package for the evaluation of odometry and SLAM," 2017. [Online]. Available: https://github.com/MichaelGrupp/evo
