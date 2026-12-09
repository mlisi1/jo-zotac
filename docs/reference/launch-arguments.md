# Launch arguments

Launch configurations are global: an argument of an included launch file can be passed on the bringup's command
line (`full_navigation glim_view:=true`).

## `jo_bringup/launch/jo_bringup.launch.py`

| Argument | Default | Effect |
|---|---|---|
| `imu` | true | Xsens driver |
| `imu_param` | `config/imu/xsens_mti_node.yaml` | its parameter file |
| `gnss` | false | NTRIP client |
| `gnss_param` | `config/imu/ntrip-param.yaml` | its parameter file (`${NTRIP_*}` filled from `.env`) |
| `lidar` | true | Velodyne driver, point cloud, laser scan |
| `front_cam`, `back_cam` | false | RealSense drivers |
| `bunker` | false | Bunker driver + CAN up/down scripts |
| `bunker_safe_mode` | true | Bunker driver's `safe_mode` |
| `localization` | false | `jo_navigation/localization.launch.py` |
| `localization_gps` | false | `jo_navigation/localization_gps.launch.py` |
| `navigation` | false | `jo_navigation/navigation_local.launch.py` (with `rviz:=false`) |
| `navigation_gps` | false | `jo_navigation/navigation_gps.launch.py` (with `rviz:=false`) |
| `rviz` | false | RViz |
| `rviz_config` | '' | `sensors`, `navigation`, `gps_navigation` or a `.rviz` path; empty = chosen from the stacks launched |
| `glim_view` | false | GLIM's viewer |
| `use_sim_time` | false | for replays |
| `experiment` | '' | [experiments](../stack/experiments.md) to launch, comma-separated (must be built: `$JO_EXPERIMENTS`) |

## Localization (`jo_navigation`)

| Argument | Default | Launch file | Effect |
|---|---|---|---|
| `glim` | true | both | start GLIM |
| `glim_view` | false | both | GLIM's 3D viewer |
| `glim_config` | `config/glim/glim_config_bunker` | both | GLIM config directory |
| `glim_anchor_frame` | `base` | both | origin of GLIM's frames: `base` (initial `base_link` pose) or `imu` |
| `glim_wait_lidar` | true | both | start GLIM only once the VLP-16 is at speed with lasers on (ignored with `use_sim_time`) |
| `glim_lidar_ip` | `192.168.1.201` | both | VLP-16 address for `glim_wait_lidar` |
| `visodom` | true | both | RTAB-Map visual odometry |
| `vslam` | false | both | RTAB-Map visual SLAM |
| `params_file` | `config/localization.yaml` / `localization_gps.yaml` | each | EKF/navsat parameters |
| `navsat_yaw_offset` | '' | GPS | overrides navsat's `yaw_offset` (used by jo_sim) |
| `use_sim_time` | false | both | |

## Navigation (`jo_navigation`)

`navigation_local.launch.py` / `navigation_gps.launch.py`: `params_file` (`nav2_local.yaml` /
`nav2_local_gps_voxel.yaml`), `rviz` (false), `namespace`, `use_sim_time`, `autostart` (true), `use_composition`
(False), `container_name`, `use_respawn` (False), `log_level` (info).

`send_gps.launch.py`: `mission` (a file in `missions/` or a path, required), `mode` (`auto` | `step`).

## Bunker (`bunker_base/launch/bunker_base.launch.py`)

| Argument | Default | Notes |
|---|---|---|
| `port_name` | `can0` | |
| `odom_frame`, `base_frame` | `odom`, `base_link` | frames of `/odom` |
| `odom_topic_name` | `odom` | |
| `publish_tf` | false | the track-odometry TF |
| `safe_mode` | false | the bringup sets it from `bunker_safe_mode` (true) |
| `control_rate` | 50 | publish rate [Hz] |
| `is_bunker_mini` | false | |
| `use_sim_time` | false | |

Parameters without a launch argument: `odom_cov.linear_vel_var` (0.01), `odom_cov.angular_vel_var` (0.04),
`odom_cov.pos_drift_per_m` (0.05), `odom_cov.yaw_drift_per_rad` (0.1).
