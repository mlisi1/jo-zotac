# Configuration files

| File | Configures |
|---|---|
| `compose.yaml` | container runtime: privileged, host network/IPC/PID, mounts, NVIDIA, DDS, `.env` |
| `.env` (gitignored) | `NTRIP_USERNAME`, `NTRIP_PASSWORD`; optionally `CUDA_ARCHS`, `JO_EXPERIMENTS` |
| `docker/Dockerfile` | the image; pinned refs (`GLIM_ROS_REF`, `UGV_SDK_REF`, `BUNKER_ROS2_REF`, `TESTUDO_VERSION`, ...) |
| `docker/entrypoint.sh` | CAN up, folder permissions, build of the mounted packages and of the experiments |
| `docker/utils/cyclonedds.xml` | DDS: multicast for discovery only |
| `docker/utils/utilities.sh` | aliases |
| `docker/utils/recording/*.yaml` | recording profiles (topics, storage, QoS overrides); `not_recorded.yaml`: topics left out on purpose |
| `experiments/<name>/experiment.yaml` | an [experiment](../stack/experiments.md)'s manifest; `launch/jo.launch.py` its Jo adapter |
| `docker/utils/experiments/jo_exp.py` | the experiments tool (build, check, recording merge, audit) |
| `docker/utils/dendROS/defaults.yaml` | DendROS global settings (`~/.config/dendROS`) |
| `jo_bringup/launch/jo_bringup.launch.py` | the bringup |
| `jo_bringup/config/imu/xsens_mti_node.yaml` | Xsens driver (`enable_deviceConfig: false`, filter option, lever arm) |
| `jo_bringup/config/imu/ntrip-param.yaml` | NTRIP client (caster, mountpoint; `${NTRIP_*}` placeholders) |
| `jo_bringup/config/cameras/{front,back}_d455.yaml` | RealSense drivers (serials, streams, RVL) |
| `jo_bringup/config/dendROS.yaml` | log groups and highlights |
| `jo_bringup/config/testudo.yaml` | Testudo thresholds for this robot |
| `jo_bringup/rviz/*.rviz` | the three RViz views |
| `jo_bringup/utils/can_{up,down}.sh` | CAN interface up/down |
| `jo_description/urdf/*.xacro` | frames (read-only without the maintainer) |
| `jo_navigation/config/glim/glim_config_bunker/` | GLIM, robot config (`config_sensors.json`, `config_ros.json`, ...) |
| `jo_navigation/config/localization.yaml` | local EKF |
| `jo_navigation/config/localization_gps.yaml` | odom EKF, map EKF, navsat |
| `jo_navigation/config/nav2_local.yaml` | Nav2, local |
| `jo_navigation/config/nav2_local_gps_voxel.yaml` | Nav2, GPS |
| `jo_navigation/config/visual_odom.yaml` | RTAB-Map visual odometry / SLAM |
| `jo_navigation/config/heading_alignment.yaml` | heading alignment |
| `jo_navigation/missions/*.yaml` | GPS missions |
| `host/99-jo-usb.rules`, `jo-usbfs.conf`, `jo-cpu-idle.service` | host USB and CPU settings |
| `host/jo-lidar-watchdog.{py,service}` | LiDAR motor control |
| `velodyne_driver` package: `config/VLP16-velodyne_driver_node-params.yaml` | Velodyne driver defaults (IP, rpm) |
