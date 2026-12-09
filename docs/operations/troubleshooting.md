# Troubleshooting

Start with `diagnostics` (Testudo with the robot config): it names most of these.

## Sensors

| Symptom | Likely cause | Fix |
|---|---|---|
| "Incomplete video frame detected", camera streams below 30 Hz | host USB settings missing; a camera on USB 2 | `bash host/check_host_rules.sh`; reinstall the host rules; check the cable and port |
| one camera missing | cable, port or power | `check_host_rules.sh` lists both cameras with speed and serial |
| `/velodyne_points` absent for the first ~15 s | the LiDAR is spinning up (watchdog) | wait; `journalctl -u jo-lidar-watchdog -f` |
| `/velodyne_points` never arrives | LiDAR unpowered or unreachable; watchdog not running | `curl -s http://192.168.1.201/cgi/status.json`; `systemctl status jo-lidar-watchdog` |
| LiDAR whines while idle | it was set to 0 rpm | the watchdog idles at 300 rpm; check it runs |
| GLIM: "large time difference between points and imu" | `/velodyne_points` delayed by network load | the DDS config must have `AllowMulticast=spdp` |
| IMU samples in bursts, GLIM unstable | Xsens latency timer not 1 ms | the udev rule; `check_host_rules.sh` |
| `/imu/data` axes wrong (forward on y) | the Xsens RotSensor was reset | `xsens_settings`; set it again with `--set-rotsensor` |
| no RTK fixed (float/single) | trees, buildings, multipath | test in open sky; then antenna, cable, ground plane |
| no GNSS fix at all | antenna or cable, no sky view | not a calibration problem |

## Base

| Symptom | Likely cause | Fix |
|---|---|---|
| `/cmd_vel` ignored, `command_gate` "waiting for the RC" | safe mode: no RC change seen | turn the RC on, flick SWB to RC and back |
| `command_gate` "RC signal lost (error 0x0004, latched)" | the RC dropped while SWB was in RC | clear the error on the base (power cycle), flick SWB |
| `command_gate` "no status/RC frames" | base off, CAN down, adapter unplugged | `ip link show can0`; restart `bunker_only` |
| robot doesn't move although enabled | SWB in RC (the RC has control) | SWB up (CAN) |
| `heading_align` aborts "no motion" | base in RC mode or blocked by safe mode | as above |
| `bunker_base_node` dies with `free(): invalid pointer` (exit -6), `/bunker_status` and `/odom` stop, the base keeps going under RC | ugv_sdk before `57df0c0`: the CAN protocol detector was written to after it was destroyed | rebuild the image (`UGV_SDK_REF` `57df0c0` or later); restart `bunker_only` meanwhile |

## Localization and navigation

| Symptom | Likely cause | Fix |
|---|---|---|
| GPS waypoints in the wrong direction | heading alignment not run | `heading_align 5` before every GPS mission |
| `heading_align` warns about the fit | short or curved drive, poor GPS | run again with a longer drive (`heading_align 20`) |
| GLIM: "IMU prediction is not good" | LiDAR–IMU calibration or IMU bias | see [LiDAR-IMU](../calibration/lidar.md#validating-with-glims-imu-check) |
| GLIM odometry runs away (metres per second, often on a spin in place), its output lags seconds behind | GLIM started on spin-up scans: `/glim_ros/imu_bias_with_cov` linear bias of metres/s² (normal < 0.2) | restart the localization; keep `glim_wait_lidar` on |
| GLIM output lags more and more while the robot stands still, catches up when it moves | odometry re-solving in batch every update (velocity relinearization) | the image's GLIM patch with `isam2_relinearize_thresh_velocity` 0.5 in the GLIM config; check the GLIM log line "relinearization thresholds: ... velocity=0.5" |
| `/odometry/local` jumps | something fuses the Xsens yaw | the EKFs must take only the IMU yaw rate |
| "Controller patience exceeded" near slopes | the local costmap marks sloped ground lethal | known; see [Known limits](limits.md) |
| "Collision detected in trajectory", then patience exceeded | something taller than the deck (people, bushes) within ~2 m of the path; the VoxelLayer keeps it until cleared | the BT clears the costmap and retries; keep people ~3 m away |
| `ekf_filter_node_odom`: "odometry/filtered topic status: No events recorded" (ERROR) | cosmetic: the topic is remapped to `odometry/local` | ignore |

## Tools

| Symptom | Likely cause | Fix |
|---|---|---|
| DendROS TUI falls back to plain output | `TERM` with 8 colours | `TERM=xterm-256color` is set in `compose.yaml`; use `docker compose exec` |
| Testudo full of warnings in normal operation | started without the robot config | use `diagnostics` / `health`, never `testudo watch` bare |
| `pkill` inside the container killed something on the host | `pid: host` | kill by PID |
| a node won't start: "Failed to find a free participant index for domain 0" | more than 33 ROS processes with the rmw's default | `cyclonedds.xml` sets `MaxAutoParticipantIndex` 120; check `CYCLONEDDS_URI` points to it |
| Testudo TUI has the wrong size, ignores resizes | run through DendROS's `ros2` (output piped) | `health` sets `DENDROS_DISABLE=1`; by hand: `DENDROS_DISABLE=1 ros2 run testudo testudo watch -c …` |
