# Commands and aliases

Defined in `docker/utils/utilities.sh`, `recordings.bash` and `save_map.bash`, loaded by every container shell.

## Bringup

| Command | Does |
|---|---|
| `sensors [args]` | IMU + LiDAR, sensor RViz view |
| `full_sensors [args]` | IMU, LiDAR, both cameras, GNSS with NTRIP |
| `full_navigation [args]` | cameras + local localization + local Nav2 + RViz |
| `full_gps_navigation [args]` | cameras + GNSS + GPS localization + GPS Nav2 + RViz |
| `bunker_only [args]` | CAN up, Bunker driver (safe mode on), CAN down at exit |

## Navigation

| Command | Does |
|---|---|
| `heading_align [distance_m] [ros-args]` | GPS heading alignment (default 10 m); before every GPS mission |
| `demo_circle <radius_m> <points> [ros-args]` | a circle of waypoints around the robot (local navigation) |
| `ros2 launch jo_navigation send_gps.launch.py mission:=<file> mode:=auto\|step` | run a GPS mission |

## Recording and maps

| Command | Does |
|---|---|
| `record_all <name> [ros-args]` | every topic, raw images → `bags/<ts>_<name>` |
| `record_compressed <name>` | every topic, compressed images |
| `record_sensors <name>` | sensors only, compressed images |
| `record_calib <profile> <name>` | `imu_static`, `mag`, `floor`, `motion`, `camera` |
| `save_map <name>` | GLIM map → `/saved_maps/<ts>_<name>` |
| `offline_viewer` | GLIM's offline viewer for a dump |
| `export_vslam [--rgbd] [--voxel M] [--decimation N] [db]` | RTAB-Map database → coloured `.ply` |
| `open_vslam [db]` | RTAB-Map database in databaseViewer |
| `extract_videos <bag>` | one mp4 per camera stream |

## Experiments

| Command | Does |
|---|---|
| `jo_exp new <name>` | scaffold `experiments/<name>/` (manifest + adapter) |
| `jo_exp check [<name>...]` | validate manifests |
| `jo_exp sync [<name>...]` | clone / check out the pinned source |
| `jo_exp build` | build `$JO_EXPERIMENTS` into the overlay (the entrypoint does it at start) |
| `jo_exp list` | experiments and their state |
| `jo_exp audit` | published topics that are not recorded |
| `<any bringup alias> experiment:=a,b` | launch experiments with the stack |

See [Experiments](../stack/experiments.md).

## Health and devices

| Command | Does |
|---|---|
| `diagnostics`, `health` | Testudo TUI with the robot config |
| `health_headless` | Testudo without TUI; results on `/testudo/*` |
| `xsens_settings [--set-rotsensor R P Y]` | read the Xsens's stored settings (stop its driver first); optionally write RotSensor |
| `no_gpu <cmd>` | run a GUI without the NVIDIA offload variables |

## Host (not in the container)

| Command | Does |
|---|---|
| `sudo bash host/install_host_rules.sh` | install the udev rules, usbfs, CPU idle and LiDAR watchdog services |
| `bash host/check_host_rules.sh` | check them (exit code = failed checks) |
| `journalctl -u jo-lidar-watchdog -f` | the LiDAR watchdog's log |
| `python3 /usr/local/bin/jo-lidar-watchdog.py --set <rpm> [--laser on\|off]` | set the LiDAR by hand (stop the service first) |
