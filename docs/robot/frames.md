# Frames and dimensions

The URDF (`jo_description/urdf/jo_main.urdf.xacro`) defines every frame of the robot. It is built from the CAD
model (positions as CAD coordinates in the xacro files, converted to `base_link`), and **it describes the real
robot**: don't change joints or origins without the maintainer. The simulator uses the same file.

All frames follow REP-103: **x forward, y left, z up**.

## The frames

| Frame | Parent | Position in the parent [m] | Rotation | What it is |
|---|---|---|---|---|
| `base_link` | — | — | — | the robot: on the **top deck**, centred on the upper shell |
| `base_footprint` | `base_link` | (0, 0, −0.454) | — | `base_link` projected on the ground |
| `velodyne` | `base_link` | (0.251, 0, 0.624) | — | the VLP-16 optical centre (37.7 mm above its mounting face) |
| `imu_link` | `base_link` | (0.200, 0, 0.248) | — | the Xsens |
| `front_camera_link` | `base_link` | (0.380, 0.048, 0.282) | — | front D456 reference (left IR imager) |
| `back_camera_link` | `base_link` | (−0.266, −0.048, 0.282) | yaw π | back D456, looking backwards |
| `rack` | `base_link` | (0.057, 0, 0.241) | — | the rack holding every sensor and the PC (visual/collision only) |

The camera drivers publish their own optical frames under `*_camera_link` (z forward, x right, y down).
Track links (`*_roller`, `*_belt`, covers) exist for the visual model and the simulator.

## Who publishes what

| Transform | Publisher |
|---|---|
| everything in the URDF (static) | `robot_state_publisher` (always launched by the bringup) |
| `odom → base_link` | the local EKF (`ekf_filter_node` / `ekf_filter_node_odom`) |
| `map → odom` | GLIM in local mode; the map EKF (`ekf_filter_node_map`) in GPS mode |
| camera optical frames | the RealSense drivers |

Not published: the Bunker driver's own odometry TF (`publish_tf: false`), GLIM's TF in GPS mode, the Xsens
transform (`pub_transform: false`). Exactly one publisher per transform.

## Sensor axes

- **Xsens:** its sensor axes are rotated in the device (RotSensor, set with `xsens_settings`), so `/imu/data` is
  already in the robot frame: x forward, z up. The physical unit is mounted rotated 90°; see
  [IMU and GNSS](imu-gnss.md).
- **VLP-16:** x forward (away from the cable exit), z up along the spin axis.
- **GLIM** keeps its own LiDAR–IMU transform (`T_lidar_imu` in `glim_config_bunker/config_sensors.json`). It must
  agree with the URDF; `extrinsics.py check` compares them ([Calibration](../calibration/index.md)).
