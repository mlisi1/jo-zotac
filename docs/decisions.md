# Design decisions

Why things are the way they are, one line each. Grouped by area.

## Hardware and host

| Decision | Why |
|---|---|
| Xsens axes rotated **in the device** (RotSensor), not in the URDF | the unit is physically mounted 90° off; fixing it at the source makes `/imu/data` right for every consumer, GLIM included |
| IMU at 400 Hz (device setting, `enable_deviceConfig: false`) | wanted by the maintainer; the yaml's 100 Hz is never written |
| Xsens USB `latency_timer=1` | the default 16 ms delivers 400 Hz samples in bursts |
| CPU idle states > 100 µs disabled | C3's ~1 ms exit latency made the cameras drop frames |
| USB3 LPM and autosuspend off, usbfs 1000 MB | incomplete camera frames otherwise |
| LiDAR controlled by a **host watchdog**, not by the launch files | the launch can't catch crashes, kills, boot or the old stack; the watchdog looks at what actually runs |
| LiDAR idles at **300 rpm with lasers off** | 0 rpm makes the motor whine (PWM hold); there's no motor-off setting |

## Base

| Decision | Why |
|---|---|
| Forks of `ugv_sdk` and `bunker_ros2` | upstream reported one motor driver of two, published a stray TF, had zero odometry covariance and no clean shutdown |
| `publish_tf: false` on the Bunker driver | the EKF owns `odom → base_link`; one publisher per transform |
| Bunker base started separately (`bunker_only`) | it can be stopped on its own, and it avoids racing the CAN setup |
| Safe mode confirms the RC by a **change** (an SWB flick) | the base doesn't report the RC link: an off transmitter looks like an idle one |
| No dedicated arming switch for safe mode | the maintainer preferred not to assign a lever; the limit is documented instead |

## Localization

| Decision | Why |
|---|---|
| EKFs take only the IMU **yaw rate**, yaw from GLIM | the Xsens heading is magnetically disturbed (up to 60° off) and has zero covariance: the pose jumped 0.3–2.5 m |
| Heading alignment by a straight drive before GPS missions | GLIM's `odom` heading is arbitrary and the Xsens heading is unusable; the GPS course gives the true heading |
| navsat `wait_for_datum: true` | the datum comes from the heading alignment |
| GLIM's `map → odom` only in local mode | in GPS mode the map EKF owns it |
| GLIM starts after the LiDAR is at speed (`wait_lidar_ready.py`) | its 1 s LOOSE initialization on spin-up scans gave a 5.8 m/s² accel bias and a diverged odometry (2026-11-30) |
| Republishing GLIM yaw into the map EKF: **rejected** | "not a real solution" for the map→odom drift |
| `gtsam_points` from source | GLIM master needs `has_index`, newer than the PPA's release |
| GLIM velocity relinearization threshold 0.5 (local GLIM patch), poses/bias stay 0.1 | vibration moves the velocity estimates ~0.15 m/s per update; with one 0.1 threshold, after ~5 s standing still every odometry update became a full batch re-solve (all GPU registration factors), and GLIM fell behind +0.28 s per s (seen since June 2026). Replays 2026-12-09: no batch storm, trajectory within run-to-run spread; a global 1.0 drifted in height |

## Navigation

| Decision | Why |
|---|---|
| GPS controller `v_angular_max` 2.0 rad/s | at 5 it asked for 7.8 rad/s, the smoother clipped to 2 and the base turned ~1.4: overshoot at the goals |
| `v_angular_min_in_place` stays 1.0 | the cap must not go below what the base needs to turn |
| Local smoother cap 0.7 m/s | the maintainer's choice for the local demos |
| GPS speed cap 1.0 m/s (controller and smoother) | at 1.5/2.0 the base reached 1.39 m/s between close waypoints (field run 2026-11-30) |

## Data and tools

| Decision | Why |
|---|---|
| RViz and visual odometry subscribe best-effort | reliable subscribers blocked the camera publishers (frame drops) |
| Compressed depth as **RVL** | PNG compression of the unaligned depth ran in the camera's frame thread (frame drops) |
| Explicit topic lists in the recording profiles | a profile records exactly what it says; new topics are added on purpose |
| Heavy topics best-effort for the recorder | a slow disk drops bag messages instead of throttling GLIM/Nav2 |
| DDS multicast for discovery only | multicast data saturated the LAN and delayed the LiDAR by ~1 s |
| `MaxAutoParticipantIndex` 120 | the rmw's 32 allowed 33 processes; a full field session ran out (2026-11-30) |
| Testudo always with the robot config | bare, normal conditions show as warnings |
| One Docker image, three packages mounted | configs and launch files change without a rebuild |
| Dockerfile layers stable → volatile, each `ARG` right before its layer | bumping a fork rebuilds only the cheap tail |
| Algorithms on trial are **experiments** (manifest + overlay), not image layers | trying one needs no image rebuild and no core edits; removing one is deleting a folder |
| The manifest is **enforced** (build, launch, CI), not just documented | a node nobody declared ends up in no bag; the manifest is the only way to get an experiment built |
| Experiment topics go into **all three** profiles, plus an audit of unrecorded topics | nothing an experiment publishes is lost, whichever profile was started |
| Experiment sources pinned (commit/tag), bags carry `<bag>.experiments.yaml` | a bag must say which code produced it |
| The manifest lives only in jo-zotac | the algorithm is often someone else's repo: a fork with minimal changes + a manifest here is all it takes |
| Experiments' apt packages come from the manifests (`apt:`), installed by the image build, not at start | no Dockerfile edit per experiment; no downloads at every start; a late layer keyed on the lists only; approval = reviewing the `apt:` lines |
| An experiment's apt packages never upgrade or remove an image package (dry run first) | the core stack keeps the versions it was built and tested with; a bad list fails only that experiment |
| A broken experiment never stops the container | the robot must come up even if a trial is broken; asking for it explicitly fails loudly |
