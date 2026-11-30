# Navigation and missions

Nav2 runs in one of two configurations, both in `jo_navigation/config/`:

| | Local (`navigation:=true`) | GPS (`navigation_gps:=true`) |
|---|---|---|
| Config | `nav2_local.yaml` | `nav2_local_gps_voxel.yaml` |
| Global frame | `odom` | `map` (GPS-anchored) |
| Odometry | `/odometry/filtered` (the local EKF) | `/odometry/local` (the odom EKF) |
| Goals | poses in `odom` | lat/lon waypoints |
| Controller | Graceful controller, 20 Hz | Graceful controller, 15 Hz, `v_angular_max` 2.0 rad/s |
| Speed cap | 0.7 m/s (smoother; the controller asks up to 1.5) | 1.0 m/s (controller and smoother), 2.0 rad/s |
| Waypoint pause | 0.2 s | 3 s |

Common to both: the NavFn planner (`GridBased`), 5 cm costmaps, a circular footprint `robot_radius: 0.52`,
inflation radius 1.2 m. The local costmap is a 40 m rolling window with a **VoxelLayer on `/velodyne_points`**.

- **The turn-rate cap of 2.0 rad/s** in GPS mode matches the smoother: with 5 rad/s the controller asked for up to
  7.8 rad/s, the smoother clipped it to 2 and the base turned ~1.2–1.6, so the controller overshot and kept
  correcting at the goals. In-place turns keep `v_angular_min_in_place` 1.0, what the base needs to turn at all.
- **Camera depth** sources are defined in the GPS config but not in `observation_sources` (deferred).
- The LiDAR's lowest beam reaches the ground ~3.6 m away: low obstacles closer than ~3 m are not seen.

!!! warning "Known costmap problem (GPS config)"
    The local costmap's VoxelLayer marks sloped ground 3–4.5 m away as lethal (`min_obstacle_height: 0.15` in
    the `odom` frame) and never clears it, because the LiDAR is blind closer than that. The robot can end up
    inside lethal cells ("Controller patience exceeded"). A 2D ObstacleLayer with a higher minimum height is the
    proposed fix, **not applied** (maintainer's decision).

## Missions

### Local: RViz or a circle

With `full_navigation` up: the RViz **2D Goal Pose** tool (fixed frame `odom`), or a circle of waypoints around
the robot:

```bash
demo_circle 5 15                                   # radius 5 m, 15 waypoints, counter-clockwise
demo_circle 5 15 -p clockwise:=true -p close_loop:=true
```

The robot's pose is the centre; the first waypoint is straight ahead on the circle, each oriented along the
tangent (Nav2 `follow_waypoints` in `odom`).

### GPS: mission files

A mission is a yaml in `jo_navigation/missions/` with named points and an order:

```yaml
points:
  wp1: {lat: 43.86225649, lon: 11.12428426}
  wp2: {lat: 43.86224324, lon: 11.12434631}
mission:
  - wp1
  - wp2
```

`csv_to_mission.py` converts a CSV of surveyed points. Then, with `full_gps_navigation` up and **after**
`heading_align`:

```bash
ros2 launch jo_navigation send_gps.launch.py mission:=<name>.yaml mode:=auto   # or mode:=step
# equivalent:
ros2 run jo_navigation send_gps_waypoints.py --ros-args \
    -p mission_file:=/home/ros/src/jo_navigation/missions/<name>.yaml -p mode:=auto
```

`auto` sends all waypoints at once (Nav2 `FollowGPSWaypoints`); `step` waits for Enter before each. A bare file
name is looked up in the package's `missions/` folder. The node converts lat/lon through navsat's `/fromLL`.

The waypoints' accuracy is the GNSS's: with RTK float rather than fixed, they can be tens of centimetres off.
Survey them with the robot itself when RTK is fixed.
