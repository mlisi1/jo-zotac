# jo-zotac

Docker image that runs on **Jo**, an AgileX Bunker Pro (tracked) with a Zotac PC and an NVIDIA GPU.
It contains the drivers for every sensor and the perception, localization and navigation stack:

| Part | What |
|---|---|
| Sensors | Velodyne VLP-16, Xsens MTi (IMU + GNSS, NTRIP client for RTK), two RealSense D456 (front / back) |
| Base | AgileX Bunker Pro over CAN (`bunker_base`) |
| SLAM / localization | GLIM (LiDAR-inertial, GPU), robot_localization EKFs, navsat_transform, RTAB-Map visual odometry / SLAM |
| Navigation | Nav2 (local and GPS) |
| Tools | DendROS (`ros2` wrapper with grouped, coloured logs), Testudo (topic health), recording, calibration and map tools |

The simulator twin is [jo_sim](https://github.com/mlisi1/jo_sim) (Gazebo Harmonic). It exposes the
same ROS interface as this image, which is the reference for it.

## Repository

| Path | Content |
|---|---|
| `docker/Dockerfile`, `docker/entrypoint.sh` | the image (ROS 2 Jazzy, CUDA 13.1, everything built from source) |
| `compose.yaml` | how the container runs on the robot |
| `jo_bringup/` | top-level launch, sensor configs, RViz views, DendROS groups |
| `jo_description/` | submodule: URDF and `robot_state_publisher` |
| `jo_navigation/` | submodule: GLIM configs, EKFs, Nav2, visual odometry, GPS missions |
| `docker/utils/` | aliases, recording profiles, save_map, calibration scripts, CycloneDDS config |
| `host/` | settings for the robot PC itself (USB, CPU idle) |
| `bags/`, `saved_maps/`, `calibration/` | recordings, maps and calibration results (not in git) |

`jo_bringup`, `jo_description`, `jo_navigation` and `docker/utils` are mounted into the container
and the three packages are rebuilt (`--symlink-install`) at every start: launch files, configs, URDF
and aliases change without rebuilding the image. Only `docker/Dockerfile` and `docker/entrypoint.sh`
need `docker compose build`.

## Installation (robot PC)

1. Docker Engine ([guide](https://docs.docker.com/engine/install/ubuntu/)), usable without root
   ([guide](https://docs.docker.com/engine/install/linux-postinstall/)), Docker Compose >= 2.24.
2. NVIDIA driver and the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html).
3. Host settings, once, **on the host**:
   ```bash
   sudo bash host/install_host_rules.sh
   bash host/check_host_rules.sh          # read-only check, exit code = failed checks
   ```
   Xsens FTDI latency 1 ms (otherwise IMU samples arrive in bursts), USB autosuspend and USB3 LPM off
   for the cameras, larger usbfs buffer, no deep CPU idle states. Without them the cameras drop
   frames ("Incomplete video frame detected"). It also installs the **LiDAR watchdog**
   (`jo-lidar-watchdog.service`): the VLP-16 runs at 600 rpm with lasers on only while a
   `velodyne_driver_node` runs (any container); at boot and 15 s after the last one ends it idles at
   300 rpm with the lasers off (at 0 rpm the motor whines; only cutting its power would save the
   rest). Its log: `journalctl -u jo-lidar-watchdog -f`. Its speed (600) must match the driver's `rpm`.
4. Clone with the submodules:
   ```bash
   git clone --recursive https://github.com/mlisi1/jo-zotac.git
   ```
5. NTRIP credentials (only for RTK GNSS) in `.env`, next to `compose.yaml`. It is optional and must
   never be committed:
   ```bash
   NTRIP_USERNAME=...
   NTRIP_PASSWORD=...
   ```
6. Build and start:
   ```bash
   docker compose up -d --build
   docker compose exec jo-zotac bash      # every shell has the aliases below
   ```
   The GPU target is `CUDA_ARCHS=89` (RTX 3500 Ada); another GPU needs `CUDA_ARCHS` in `.env`.
   The forks built in the image (glim_ros2, ugv_sdk, bunker_ros2, Testudo) are pinned by build args in
   `docker/Dockerfile`; their layers come last, so bumping one rebuilds only those (`--build-arg GLIM_ROS_REF=...`).

## Running

Everything starts from `jo_bringup.launch.py`; the aliases cover the usual combinations:

| Alias | Launches |
|---|---|
| `sensors` | IMU + LiDAR (the launch defaults) |
| `full_sensors` | IMU, LiDAR, both cameras, GNSS with NTRIP |
| `full_navigation` | sensors + cameras + local localization (GLIM + EKF) + Nav2 + RViz |
| `full_gps_navigation` | the GPS variant: dual EKF + navsat + GPS Nav2 + RViz |
| `bunker_only` | the base only: CAN up, `bunker_base` (CAN down when it stops) |

Start the base in its own terminal (`bunker_only`), separately from the stack, so it can be stopped
on its own.

**Safe mode** (on by default): the base driver forwards `/cmd_vel` only once the RC transmitter has
proven to be on. The Bunker doesn't report the RC link, so after turning the RC on **flick SWB to RC
and back to CAN once** (or move a stick). If the RC drops, the base latches an "RC signal lost"
error: the driver sends one stop command and blocks `/cmd_vel` until that error is cleared on the
base and SWB is flicked again. `/bunker_status` `command_gate` says why it is blocked. With the RC on,
SWB still decides who drives. `bunker_only bunker_safe_mode:=false` restores the base's own behaviour
(it takes CAN commands with the RC off).
**Limit:** turning the RC off while SWB is in CAN is **not** detected (the base reports nothing in
that case): `/cmd_vel` stays enabled. Switch SWB to RC before putting the transmitter down.

The base driver ([mlisi1/bunker_ros2](https://github.com/mlisi1/bunker_ros2) `dev`) publishes `/odom` (track
odometry, `odom -> base_link`, no TF: the EKF owns it), `/bunker_status` (battery, errors, control
mode, both motor drivers, per-track odometers, lights, the safe-mode state) and `/bunker_rc_state`
(RC switches and sticks).

Launch arguments (booleans unless noted), all appendable to the aliases:

| Argument | Default | |
|---|---|---|
| `imu`, `lidar` | true | Xsens MTi, Velodyne |
| `gnss` | false | NTRIP client (needs the IMU, internet and `.env`) |
| `front_cam`, `back_cam` | false | RealSense cameras, bound to their serial numbers |
| `bunker` | false | Bunker base (prefer `bunker_only` in another terminal) |
| `bunker_safe_mode` | true | Bunker accepts `/cmd_vel` only while the RC is connected |
| `localization` / `localization_gps` | false | GLIM + EKF / dual EKF + navsat |
| `navigation` / `navigation_gps` | false | Nav2 for local / GPS localization |
| `rviz` | false | RViz, with the view `rviz_config` |
| `rviz_config` | (auto) | `sensors`, `navigation`, `gps_navigation` or a `.rviz` path |
| `glim_view` | false | GLIM's own 3D viewer (needs a display) |
| `visodom`, `vslam` | | RTAB-Map visual odometry / SLAM, see `jo_navigation` |
| `imu_param`, `gnss_param` | `jo_bringup/config/imu/` | yaml paths |

### RViz

There is one RViz, started by `jo_bringup` with `rviz:=true`. Every alias selects its view
(`rviz_config`), so `sensors rviz:=true` opens the sensor view, and `full_gps_navigation` opens the GPS
one. Without `rviz_config` the view follows the stacks launched. The views are in `jo_bringup/rviz/`:

- `sensors`: LiDAR, camera clouds and images, TF (fixed frame `base_footprint`)
- `navigation`: Nav2 (costmaps, plan, footprint), GLIM map, `/odometry/local` (fixed frame `map`)
- `gps_navigation`: Nav2, `/odometry/global` and `/odometry/gps` (fixed frame `map`)

## Missions

**Local** (`full_navigation`, `odom` frame): RViz *2D Goal Pose*, or `demo_circle <radius_m> <points>`
(e.g. `demo_circle 5 15`) for a circle of waypoints around the robot.

**GPS** (`full_gps_navigation`):

1. `heading_align [distance_m]` (default 10 m; 3-5 m worked in the 2026-11-24 field tests): Enter, the robot
   drives straight, Enter applies the GPS heading to navsat. GLIM's `odom` frame has an arbitrary
   heading, so this is needed **before every GPS mission**. No obstacle avoidance: keep the RC in hand.
2. The mission (a yaml of named lat/lon points and a sequence, in `jo_navigation/missions/`):
   ```bash
   ros2 run jo_navigation send_gps_waypoints.py --ros-args \
       -p mission_file:=/home/ros/src/jo_navigation/missions/<mission>.yaml -p mode:=auto   # or step
   ```

RTK needs the NTRIP client (`gnss:=true`, already in `full_gps_navigation`), internet and `.env`.
Details in `jo_navigation`.

## Maps

`save_map <name>` saves to `saved_maps/<YYYYmmdd_HHMMSS>_<name>/`: GLIM's dump (opens with
`offline_viewer`), `map.pcd`, `map.pgm` + `map.yaml` (Nav2 map server) and `map_anchor.txt`.

- GLIM running: it saves through GLIM's `save_map` service, while SLAM keeps running.
- GLIM stopped: it copies the dump GLIM wrote at shutdown, `saved_maps/glim_last_run/`. That folder
  holds the last run only and is cleared when GLIM starts again.

`export_vslam` / `open_vslam` export or open the RTAB-Map database of a `vslam:=true` run
(`saved_maps/*_rtabmap/rtabmap.db`).

## Recording

```bash
record_all <name>          # every topic of the stack, raw images
record_compressed <name>   # the same with compressed images
record_sensors <name>      # sensors only (offline reprocessing), compressed images
record_calib <profile> <name>   # calibration recordings: imu_static, mag, floor, motion, camera
```

Bags go to `bags/<YYYYmmdd_HHMMSS>_<name>` (MCAP). The topic lists, QoS overrides and storage
settings are in `docker/utils/recording/*.yaml`: a new topic has to be added there to be recorded.
`extract_videos <bag>` writes one mp4 per camera stream.

## Tools

- **DendROS**: `ros2` in the container is DendROS's wrapper. Launch output is grouped (SENS, BASE,
  GLIM, LOC, NAV, ...) by `jo_bringup/config/dendROS.yaml`; global settings (`dendros config`) are
  kept in `docker/utils/dendROS/`.
- **Testudo** (topic rate, latency, content): `diagnostics` / `health` (TUI) or `health_headless`
  (results on `/testudo/*`), all with the robot config `jo_bringup/config/testudo.yaml`. Don't run
  `testudo watch` without it.
- **Calibration**: `docker/utils/calib/` (Allan variance, magnetometer check, floor plane, LiDAR-IMU
  rotation, straight-drive yaw, extrinsics consistency), on `record_calib` bags. Results go to
  `calibration/runs/`.
- `xsens_settings [--set-rotsensor R P Y]`: reads the MTi's stored settings (alignment, filter,
  outputs); stop the Xsens driver first.
- `no_gpu <cmd>` runs a GUI without the NVIDIA offload variables.

## Notes

- DDS is CycloneDDS with multicast for discovery only (`docker/utils/cyclonedds.xml`): multicast data
  saturated the LAN and delayed `/velodyne_points`.
- The container runs with `pid: host`: `pkill -f` inside it also matches host processes.
- The submodules follow the `dev` branch; `main` is the release branch. A submodule change is
  committed (and pushed) there first, then the pointer bump here.
- The Xsens is mounted rotated on the robot. Its axes are corrected in the device (RotSensor, set
  with `xsens_settings`), so `/imu/data` is already in the robot frame (x forward, z up).
