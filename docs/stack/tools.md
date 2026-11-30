# DendROS and Testudo

## DendROS: grouped, coloured logs

[DendROS](https://github.com/mlisi1/DendROS) wraps `ros2`: in the container, `ros2` is DendROS's shell function
(never `exec ros2`). A launch's output is grouped by subsystem, with a coloured badge per group and highlighted
key lines; a TUI mode is also available.

| Group | Badge | Nodes |
|---|---|---|
| sensors | SENS | Velodyne, Xsens, NTRIP, RealSense |
| base | BASE | `bunker_base`, the CAN scripts |
| glim | GLIM | GLIM |
| localization | LOC | EKFs, navsat, RTAB-Map |
| navigation | NAV | Nav2 |
| missions | MIS | `send_gps_waypoints`, `heading_alignment`, `demo_circle` |
| system | SYS | `robot_state_publisher`, RViz, Testudo |

- Config: `jo_bringup/config/dendROS.yaml` (groups, highlights, palette rules at the top). Global settings:
  `docker/utils/dendROS/defaults.yaml`, mounted as `~/.config/dendROS` (a directory mount, because
  `dendros config` saves with an atomic rename).
- Highlights only on INFO and plain stdout lines (WARN and ERROR are already coloured). Colours have fixed
  meanings: bold white = something starts, mint = it ended well, crimson inverted = it ended badly, violet =
  cancel/reset. No yellow or orange.
- **Every new node** goes into its group in this file.

## Testudo: topic health

[Testudo](https://github.com/mlisi1/testudo) checks the rate, latency and content of every topic, the TF tree and
the nodes' CPU and memory.

```bash
diagnostics          # = health: the TUI with the robot config
health_headless      # no TUI; results on /testudo/overall and /testudo/<plugin>
```

- Robot config: `jo_bringup/config/testudo.yaml` (only what differs from Testudo's defaults on this robot): GLIM
  and `rgbd_odometry` CPU/memory levels, covariance limits for `/odometry/gps` and `/odometry/global`, IMU-008
  hidden (the Xsens publishes zero covariances), `/motion_target` event-driven.
- **Never run `testudo watch` bare**: without the robot config, normal conditions show as warnings.
- The `/testudo/*` topics are in every recording profile.
