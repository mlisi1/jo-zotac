# Computer and network

A **Zotac ZBOX** with an NVIDIA **RTX 3500 Ada** (CUDA architecture 89). It runs the whole stack in Docker;
GLIM uses the GPU.

## Host settings

Installed by `sudo bash host/install_host_rules.sh`, checked (read-only) by `bash host/check_host_rules.sh`:

| File | Does | Why |
|---|---|---|
| `99-jo-usb.rules` | Xsens FTDI `latency_timer=1`; USB autosuspend off; USB3 LPM off on the D456 ports | default 16 ms latency delivers 400 Hz IMU samples in bursts; LPM and autosuspend cause incomplete camera frames |
| `jo-usbfs.conf` | `usbfs_memory_mb=1000` | Intel's recommendation for RealSense |
| `jo-cpu-idle.service` | disables CPU idle states with exit latency > 100 µs | the ~1 ms exit latency of C3 made the cameras deliver incomplete frames |
| `jo-lidar-watchdog.py` + `.service` | LiDAR at 600 rpm with lasers on only while a Velodyne driver runs, else 300 rpm and lasers off | see [LiDAR](lidar.md) |

`check_host_rules.sh` returns the number of failed checks; it also reports the cameras' USB speed and serials,
the Xsens latency timer and the LiDAR state.

## Container runtime

`compose.yaml`:

- **privileged**, `network_mode: host`, `ipc: host`, `pid: host`, the whole `/dev` mounted: drivers see the
  hardware, CAN and the network directly.
- NVIDIA runtime; X11 forwarded for RViz and GUIs (`no_gpu <cmd>` runs a GUI without the NVIDIA offload
  variables).
- `env_file: .env` (optional): only the NTRIP credentials.
- Mounts: the three ROS packages and `docker/utils` (live code), `bags/`, `saved_maps/`, `calibration/`, and
  `docker/utils/dendROS/` as `~/.config/dendROS`.

!!! warning "`pid: host`"
    The container shares the host's process table. `pkill -f <pattern>` inside the container can kill host
    processes. Kill by PID or process group.

## DDS

`RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`, configured by `docker/utils/cyclonedds.xml` with
`AllowMulticast=spdp`: **multicast for discovery only**, data unicast. Multicast data saturated the LAN together
with the VLP-16's broadcasts, and delayed `/velodyne_points` by ~1 s.

**Participant limit.** `rmw_cyclonedds_cpp` (Jazzy) runs Cyclone with `ParticipantIndex=auto` and
`MaxAutoParticipantIndex=32`: at most 33 processes with a ROS context on the host, the 34th fails with "Failed to
find a free participant index for domain 0". A full GPS session (navigation + `bunker_only` + Testudo + recorder +
`heading_align`) hit it on 2026-11-30. `cyclonedds.xml` raises it to 120 (checked in the Jazzy image: 60
processes start, and a pub/sub pair beyond index 32 communicates).

All processes use ROS domain 0. Tests on a shared machine must use another domain.

## Networks

- **Sensor LAN**: the VLP-16 at `192.168.1.201` (subnet `192.168.1.0/24`).
- **Laptop link**: the robot's hotspot; the laptop reaches the robot at `10.42.0.1` (`ssh jo-opc@10.42.0.1`).
- **Internet** (for NTRIP): mobile data. Image rebuilds download over it: prefer cached rebuilds.
