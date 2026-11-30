# Bringup

Everything starts from one launch file, `jo_bringup/launch/jo_bringup.launch.py`, with switches. The robot
description (`robot_state_publisher`) always launches. Aliases cover the usual combinations.

## Aliases

| Alias | Launches |
|---|---|
| `sensors` | IMU + LiDAR (the launch defaults), sensor RViz view |
| `full_sensors` | IMU, LiDAR, both cameras, GNSS with NTRIP |
| `full_navigation` | both cameras + local localization (GLIM + EKF) + local Nav2 + RViz |
| `full_gps_navigation` | both cameras + GNSS + GPS localization (two EKFs + navsat) + GPS Nav2 + RViz |
| `bunker_only` | CAN up, the Bunker driver (safe mode on), CAN down when it stops |

Start the base with `bunker_only` in its own terminal, separately from the stack, so it can be stopped on its
own (and so it doesn't race the CAN setup).

Any launch argument can be appended: `sensors rviz:=true`, `full_navigation vslam:=true`.

## Launch arguments

| Argument | Default | Launches |
|---|---|---|
| `imu` | true | Xsens MTi (`config/imu/xsens_mti_node.yaml`) |
| `gnss` | false | NTRIP client (needs internet and `.env`) |
| `lidar` | true | Velodyne VLP-16 (driver, point cloud, laser scan) |
| `front_cam` / `back_cam` | false | RealSense D456, bound to their serial numbers |
| `bunker` | false | `bunker_base` + `can_up.sh` (`can_down.sh` on shutdown); prefer `bunker_only` |
| `bunker_safe_mode` | true | the base takes `/cmd_vel` only once the RC proved to be on |
| `localization` | false | `jo_navigation/localization.launch.py`: GLIM + EKF |
| `localization_gps` | false | `localization_gps.launch.py`: GLIM + two EKFs + navsat |
| `navigation` / `navigation_gps` | false | Nav2, local or GPS configuration |
| `rviz` | false | the one RViz, with the view `rviz_config` |
| `rviz_config` | (auto) | `sensors`, `navigation`, `gps_navigation` (`jo_bringup/rviz/<name>.rviz`) or a path |
| `glim_view` | false | GLIM's own 3D viewer (needs a display) |
| `visodom`, `vslam` | true, false | RTAB-Map visual odometry / visual SLAM (passed to the localization launch) |
| `imu_param`, `gnss_param` | `config/imu/...` | yaml paths |
| `use_sim_time` | false | for bag replays |

Launch configurations are global, so an argument of an included launch file (e.g. `glim_anchor_frame`) can be
passed on the bringup's command line. The complete list is in [Launch arguments](../reference/launch-arguments.md).

## RViz

There is one RViz, started by the bringup with `rviz:=true`. Each alias picks its view; without
`rviz_config` the view follows the stacks launched.

| View | Shows | Fixed frame |
|---|---|---|
| `sensors` | LiDAR, camera clouds and images, TF | `base_footprint` |
| `navigation` | Nav2 (costmaps, plan, footprint), the GLIM map | `map` |
| `gps_navigation` | Nav2 (costmaps, plan, footprint) | `map` |

RViz subscribes best-effort, so it can't slow the camera drivers down. The views show no odometry displays (not
needed; check odometry with `ros2 topic echo` or Testudo).
