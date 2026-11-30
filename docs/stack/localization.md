# Localization

Jo localizes with **GLIM** (LiDAR-inertial odometry and SLAM on the GPU), fused by **robot_localization** EKFs.
In GPS mode, **navsat_transform** anchors the map to the GNSS position, after a short **heading alignment**
drive. The launch files and configs are in `jo_navigation`.

## GLIM

`glim_ros` (the `mlisi1/glim_ros2` fork, branch `dev`) with the robot config
`jo_navigation/config/glim/glim_config_bunker` (don't change it without the maintainer; jo_sim experiments go
into `glim_config_bunker_sim`).

| Output | Use |
|---|---|
| `/glim_ros/odometry/local` | optimized odometry of `base_link` (what the EKFs fuse) |
| `/glim_ros/odom`, `/glim_ros/odom_corrected` | GLIM's own odometry outputs |
| `map → odom` TF | in local mode only (`map_odom_mode: external`: the EKF owns `odom → base_link`) |
| the map | saved with `save_map`; dumped to `/saved_maps/glim_last_run` at shutdown |

- Inputs: `/velodyne_points` and `/imu/data` (400 Hz). `T_lidar_imu` (LiDAR–IMU transform) and the IMU noise
  are in `config_sensors.json` ([Calibration](../calibration/lidar.md)).
- `glim_anchor_frame` (default `base`): the origin of GLIM's frames is the initial `base_link` pose (x, y, z,
  yaw); `imu` would use the initial IMU pose, upstream's behaviour.
- **GLIM waits for the LiDAR** (`glim_wait_lidar`, default true): `wait_lidar_ready.py` polls the VLP-16's web API
  and GLIM starts once the lasers are on and the motor is at the commanded rpm for 2 s (+1 s). GLIM's `LOOSE`
  initialization estimates gravity, velocity and IMU bias from the LiDAR odometry of its first second; started
  while the watchdog spins the sensor up from idle, it began with a 5.8 m/s² accelerometer bias, fell behind and
  diverged on the first spin in place (field bag `20261130_134042`). Skipped with `use_sim_time` (jo_sim,
  replays); if the sensor can't be read within 60 s GLIM starts anyway, with a warning.
- `glim_view:=true` opens GLIM's 3D viewer (needs a display).
- GLIM's `odom` frame has an **arbitrary heading**: the robot's heading when GLIM started.

## Local mode (`localization:=true`)

One EKF, `ekf_filter_node` (`config/localization.yaml`), in the `odom` frame, 60 Hz, 2D mode:

| Input | Fuses |
|---|---|
| `glim_ros/odometry/local` | x, y, yaw |
| `imu/data` | **yaw rate only** |
| `visodom/odom` (RTAB-Map) | x, y differentially (as velocity), vx |

Outputs `/odometry/filtered` and `odom → base_link`. GLIM publishes `map → odom`.

## GPS mode (`localization_gps:=true`)

`config/localization_gps.yaml`:

| Node | Frame | Fuses | Publishes |
|---|---|---|---|
| `ekf_filter_node_odom` (30 Hz) | `odom` | as the local EKF | `/odometry/local`, `odom → base_link` |
| `navsat_transform_node` (4 Hz) | — | `/gnss`, `/odometry/local` heading | `/odometry/gps` (GPS in `map`) |
| `ekf_filter_node_map` (15 Hz) | `map` | `/odometry/local` yaw, vx, vyaw; `/odometry/gps` x, y | `/odometry/global`, `map → odom` |

navsat settings: `wait_for_datum: true` (the datum comes from the heading alignment), `use_odometry_yaw: true`,
`yaw_offset: 0.0`, `zero_altitude: true`. GLIM runs without publishing TF in this mode.

## Why the IMU gives only its yaw rate

The Xsens heading (magnetometer-referenced) is disturbed on the robot: in the 2026-11-23 field runs it was up to
60° off GLIM after spins, and it's published with zero covariance, so the EKF trusted it over GLIM and the pose
jumped by 0.3–2.5 m per update. Yaw now comes from GLIM; the IMU contributes its gyro.

## Heading alignment

Because GLIM's `odom` heading is arbitrary and the Xsens heading is unusable, the map's orientation relative to
north is measured once per session by driving straight:

```bash
heading_align          # 10 m (default)
heading_align 5        # 5 m: enough in the 2026-11-24 field tests
```

1. It checks that GLIM, `/odometry/global` and navsat are up and prints the GPS state.
2. **Enter**: it drives straight forward at 0.3 m/s on `/cmd_vel` (**no obstacle avoidance**: keep the RC in
   hand). Any GPS quality is accepted.
3. It fits a line through the `/gnss` fixes (the true course) and compares it with GLIM's heading over the same
   stretch: that's the GLIM-to-ENU rotation. Poor fits are shown as warnings.
4. **Enter**: it applies the result through navsat's `~/datum` service.

Run it again for a better result (e.g. a longer drive, `heading_align 20`). Ctrl-C stops the robot at any time.
Node: `jo_navigation/scripts/heading_alignment_node.py`, parameters in `config/heading_alignment.yaml`
(`dry_run`, speeds, gates, `confirm_interface: service` for remote use).

Field result (2026-11-24): map heading error from −170° to −1…−6°; GPS course fit residual 0.017 m.

## Visual odometry and visual SLAM

`visodom:=true` (default) runs RTAB-Map's `rgbd_odometry` on the cameras (`/visodom/odom`), fused
differentially. `vslam:=true` adds RTAB-Map SLAM; its database goes to `/saved_maps/*_rtabmap/rtabmap.db`
([Recording and maps](recording.md)). Both subscribe best-effort so they can't slow the cameras.
