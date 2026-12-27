# Problems encountered

Environment: Ubuntu 24.04 (WSL 2), ROS 2 Jazzy, OpenVINS commit `69488123ed`.

## 1. `ov_msckf` does not compile on ROS 2 Jazzy

* **Symptom:** `fatal error: image_transport/image_transport.h: No such file or directory`, then the
  same error for `tf2_geometry_msgs/tf2_geometry_msgs.h`. The other four packages built.
* **Diagnosis:** listing `/opt/ros/jazzy/include` showed that `image_transport`, `cv_bridge` and
  `tf2_geometry_msgs` provide these headers only as `.hpp`. OpenVINS includes the `.h` names.
* **Fix:** changed four includes in `ROS2Visualizer.h` and `ROSVisualizerHelper.h` from `.h` to
  `.hpp`. No algorithm code changed. Saved as `patches/openvins-jazzy-headers.patch`; apply it with
  `git apply` from the `open_vins` folder before building.

## 2. Dataset download stalled

* **Symptom:** the download stopped growing just short of the end, while `curl` kept running.
* **Diagnosis:** the partial files' sizes and modification times had not changed for minutes.
* **Fix:** `fetch_euroc_sequence.py` now drops a connection slower than 1 KB/s for 20 s and resumes
  from the last byte. The finished bag matches the CRC-32 stored in the archive (`001e8ccc`).

## 3. Evaluation script stopped before the trajectory plot

* **Symptom:** `evo_rpe: error: argument -u/--delta_unit: invalid choice: 's'`. A second run into the
  same folder also crashed with `EOFError`.
* **Diagnosis:** evo 1.38.3 accepts only frames, degrees, radians and metres as the RPE unit. It also
  asks for confirmation before overwriting result files, which fails in a script.
* **Fix:** the short-horizon RPE uses 20 frames, about 1 s at the 20 Hz camera rate, and
  `--no_warnings` skips the prompt.

## 4. Limited memory for compiling

* **Risk:** WSL has 5.8 GiB of RAM, and OpenVINS has large C++ files.
* **Precaution:** built with `MAKEFLAGS=-j2` and `colcon build --parallel-workers 1`. No compiler
  process was killed.

## 5. Position error three times the paper's because of lost IMU messages

* **Symptom:** the first stereo run had an ATE of 0.184 m / 2.98 deg; the paper reports 0.061 m / 0.856 deg.
* **Diagnosis:** no camera frames were missing from the output and processing kept up (about 74 Hz).
  But OpenVINS publishes one `odomimu` message per IMU reading, and only 19,636 of 27,990 were
  recorded, although the source bag has no IMU gaps. The IMU subscription uses `SensorDataQoS`: best
  effort with a queue of 5 messages, or 25 ms at 200 Hz. Likely explanation: the queue overflows while
  an image is being processed.
* **Fix:** changed the subscription to reliable with a queue of 2000. Saved as
  `patches/openvins-imu-queue.patch`.
* **Check:** repeating the run at the same speed with only this change gave all 27,990 messages and an
  ATE of 0.044 m / 0.58 deg. Three more runs gave an identical trajectory. Four more runs of the
  released code lost 30 to 33% of the updates each: three had an ATE of 0.108 to 0.190 m, and run 4
  diverged (630 m). Other programs were also running on the computer during run 4.

## 6. Benchmark script hung after playback

* **Symptom:** playback finished, but the script never ended and was stopped by a timeout.
* **Diagnosis:** the pose recorder was still running. Background jobs in a non-interactive shell ignore
  SIGINT, so the script's stop signal had no effect.
* **Fix:** `set -m` in `run_benchmark.sh` turns on job control, so the signal is received.

## 7. Trajectory not saved when running from a terminal

* **Symptom:** the first run with RViz played correctly but ended with `FileNotFoundError` for the
  recorded poses.
* **Diagnosis:** after fix 6, the pose recorder was paused as soon as it started (process state `T`).
  With job control on, a background job that reads from the terminal is stopped, and
  `ros2 bag record` listens for key presses.
* **Fix:** start the background programs with `< /dev/null`. The script now also stops with an error if
  the recorder does not start.
