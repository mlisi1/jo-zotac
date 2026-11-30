# Calibration

Every calibration step for Jo, and where each result is written. Do them **in this order**: later steps rely on
earlier ones.

| Step | Gives | Page |
|---|---|---|
| 0. Timing checks | trustworthy stamps for everything below | [below](#before-you-start) |
| 1. Conventions | frames, origins, transform formats | [Conventions](conventions.md) |
| 2. Consistency check | URDF and GLIM agree on LiDAR–IMU | [LiDAR and LiDAR-IMU](lidar.md#consistency-check) |
| 3. IMU noise (Allan variance) | GLIM's IMU noise parameters | [IMU noise and magnetometer](imu.md#imu-noise-allan-variance) |
| 4. Magnetometer | hard/soft-iron correction in the Xsens | [IMU noise and magnetometer](imu.md#magnetometer) |
| 5. GNSS lever arm | antenna offset in the Xsens | [GNSS lever arm and track odometry](other.md#gnss-antenna-lever-arm) |
| 6. base_link–LiDAR | LiDAR roll, pitch, height, yaw | [LiDAR and LiDAR-IMU](lidar.md#base_link-lidar) |
| 7. LiDAR–IMU | GLIM's `T_lidar_imu` and time offset | [LiDAR and LiDAR-IMU](lidar.md#lidar-imu) |
| 8. Cameras | firmware, depth, camera IMUs | [Cameras](cameras.md) |
| 9. Cameras–LiDAR | camera joints in the URDF | [Cameras](cameras.md#cameras-lidar) |
| 10. Track odometry | scale, effective track width (optional) | [GNSS lever arm and track odometry](other.md#bunker-track-odometry) |

Where each value ends up, the validation checklist and how calibration data is kept: [Where values
live](values.md).

!!! note "Calibrated values are robot frames"
    URDF joints and GLIM's robot config are the real robot's: change them only with the maintainer, and only with
    a result that's consistent across recordings.

## Tools

Everything runs **inside the container**. `docker/utils` is mounted at `/home/ros/utils`, so scripts and
recording profiles are live without a rebuild.

**Recording:** `record_calib <profile> <name>` → `/home/ros/bags/<timestamp>_calib_<profile>_<name>`, indexed
MCAP.

| Profile | Topics | Used in |
|---|---|---|
| `imu_static` | `/imu/data`, `/imu/mag`, `/temperature`, `/status`, `/tf_static` | IMU noise |
| `mag` | `/imu/mag`, `/imu/data`, `/tf_static` | magnetometer |
| `floor` | `/velodyne_points`, `/tf_static` | floor plane |
| `motion` | `/velodyne_points`, `/velodyne_packets`, `/imu/data`, `/glim_ros/odom`, `/tf_static`, `/robot_description` | LiDAR yaw, LiDAR–IMU |
| `camera` | `/velodyne_points`, both cameras' `color/image_raw` + `color/camera_info`, `/tf_static` | cameras–LiDAR |

**Processing:** `python3 /home/ros/utils/calib/<script> <bag> [options]` (`--help` on each). A bare bag name is
looked up in `/home/ros/bags`.

| Script | Does |
|---|---|
| `allan_variance.py` | Allan deviation per axis, noise density N, bias random walk K, suggested GLIM values |
| `mag_check.py` | checks the magnetometer calibration: hard-iron offset, soft-iron ratio, heading error |
| `floor_plane.py` | LiDAR roll, pitch and height from the floor plane |
| `straight_drive_yaw.py` | IMU/LiDAR yaw on the robot from straight drives |
| `lidar_imu_rotation.py` | LiDAR–IMU rotation and time offset (LiDAR-only ICP vs gyro) |
| `extrinsics.py check` | URDF vs GLIM on LiDAR–IMU |
| `extrinsics.py imu-from-lidar` | the `imu.xacro` values from GLIM's `T_lidar_imu` |
| `extrinsics.py camera` | converts a camera–LiDAR calibration into the URDF camera joint |

Each script writes a run folder `calibration/runs/<time>_<step>__<bag>/` (`result.yaml`, `meta.yaml`, plots).

## Before you start

**Timing must be right before any calibration**: a time offset shows up as a false rotation or translation in
every motion-based method.

| Item | State | Check |
|---|---|---|
| Xsens USB latency | `latency_timer = 1` (udev) | `cat /sys/bus/usb-serial/devices/ttyUSB0/latency_timer` → `1` |
| USB autosuspend | off | `cat /sys/bus/usb/devices/*/power/control` → all `on` |
| CPU deep idle | disabled (`jo-cpu-idle.service`) | `bash host/check_host_rules.sh` |
| DDS | multicast for discovery only | `ros2 topic delay /velodyne_points` → a few ms |
| IMU / LiDAR stamps | host clock, lag ~1 ms / ~3–6 ms | `ros2 topic delay /imu/data`, `/velodyne_points` |

After a new PC or a reinstall, rerun `sudo bash host/install_host_rules.sh` first.

Rules for calibration recordings:

- Use the matching `record_calib` profile: few topics, small bags.
- Record with the stack in a known state. GLIM, the EKF and Nav2 aren't needed, except GLIM for the yaw drive.
- No heavy jobs on the PC while recording (bag processing, rebuilds, `record_all`).
- Add the conditions (place, weather, hardware changes) to the run's `meta.yaml` `notes`.
