# Topics and frames

The robot's ROS interface. jo_sim exposes the same one (topics, types, frames, TF ownership, rates); this
repository is the reference. The list follows the `record_all` profile.

## Sensors

| Source | Topics |
|---|---|
| Velodyne | `/velodyne_packets`, `/velodyne_points` (10 Hz, frame `velodyne`), `/scan` |
| Xsens | `/imu/data` (400 Hz, `imu_link`), `/imu/mag` (100 Hz), `/imu/acceleration`, `/imu/angular_velocity`, `/imu/time_ref`, `/imu/utctime`, `/filter/{euler,free_acceleration,quaternion,twist,velocity,positionlla}`, `/pressure`, `/temperature`, `/status` |
| GNSS / RTK | `/gnss` (4 Hz), `/gnss_pose`, `/nmea`, `/rtcm`, `/ntrip/diagnostics` |
| Cameras (each of `/front_camera/camera`, `/back_camera/camera`) | `color/image_raw`, `depth/image_rect_raw`, `infra1/image_rect_raw`, `infra2/image_rect_raw`, `aligned_depth_to_color/image_raw` (30 Hz), their `camera_info` and `metadata`, `accel/sample`, `gyro/sample`, `extrinsics/depth_to_*`; compressed variants in `record_compressed` |

## Base

| Topic | Type | Notes |
|---|---|---|
| `/cmd_vel` | `geometry_msgs/Twist` | to the base; gated by safe mode |
| `/odom` | `nav_msgs/Odometry` | 50 Hz, `odom → base_link`, no TF |
| `/bunker_status` | `bunker_msgs/BunkerStatus` | 50 Hz |
| `/bunker_rc_state` | `bunker_msgs/BunkerRCState` | 50 Hz |

## Localization

| Topic | Publisher |
|---|---|
| `/glim_ros/odometry/local` | GLIM: optimized odometry of `base_link` (EKF input) |
| `/glim_ros/odom`, `/glim_ros/odom_corrected`, `/glim_ros/odometry/global` | GLIM |
| `/glim_ros/grid` | GLIM occupancy grid (latched) |
| `/glim_ros/imu_bias_with_cov`, `/glim_ros/odometry/imu_rate` | GLIM: IMU bias per scan; IMU-rate state |
| `/odometry/filtered` | the local EKF (local mode) |
| `/odometry/local` | the odom EKF (GPS mode) |
| `/odometry/global` | the map EKF (GPS mode) |
| `/odometry/gps` | navsat_transform: the GPS position in `map` |
| `/gps/filtered`, `/accel/filtered` | EKF / navsat side outputs |
| `/visodom/odom`, `/visodom/odom_info_lite` | RTAB-Map visual odometry |
| `/visodom/{info,mapGraph,mapPath,map,localization_pose}` | RTAB-Map SLAM (`vslam:=true`) |
| `/heading_alignment/status`, `/heading_alignment/ready`, `/heading_alignment_node/pending_confirmation` | heading alignment (latched) |
| `/set_pose`, `/initialpose` | pose resets |

## Navigation

Nav2: `/cmd_vel_nav`, `/cmd_vel_teleop`, `/preempt_teleop`, `/goal_pose`, `/waypoints`, `/clicked_point`,
`/motion_target`, `/plan`, `/plan_smoothed`, `/local_plan`, `/transformed_global_plan`, `/behavior_tree_log`,
`/speed_limit`, `/slowdown`, `/controller_selector`, `/planner_selector`,
`/{global,local}_costmap/{costmap,costmap_updates,footprint,published_footprint}`, `/local_costmap/voxel_grid`,
`/local_costmap/clearing_endpoints`, and the lifecycle nodes' `transition_event` topics.

## Robot state, logs, tools

`/tf`, `/tf_static`, `/robot_description`, `/joint_states`, `/diagnostics`, `/rosout`, `/parameter_events`;
Testudo: `/testudo/{overall,faults,nodes,vitals,localization,imu,gnss,image_stream,point_stream,velocity_command,costmap,actions,bt_log,tf_watch}`
(all `DiagnosticArray`).

## TF tree

```
map ──(GLIM in local mode | map EKF in GPS mode)──▶ odom ──(odom EKF)──▶ base_link
base_link ──(static, URDF)──▶ base_footprint, velodyne, imu_link, front_camera_link, back_camera_link, rack, tracks
front_camera_link / back_camera_link ──(RealSense drivers)──▶ *_optical_frame, ...
```

Positions: [Frames and dimensions](../robot/frames.md).
