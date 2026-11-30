# First bringup

Start the sensors, check them, look at the data. No motion yet.

## Start the sensors

In a container shell:

```bash
sensors rviz:=true       # IMU + LiDAR, with the sensor view in RViz
full_sensors             # IMU + LiDAR + both cameras + GNSS with NTRIP
```

Both are aliases for `ros2 launch jo_bringup jo_bringup.launch.py` with different arguments; any
[launch argument](../reference/launch-arguments.md) can be appended.

What to expect in the log (grouped and coloured by DendROS, see [DendROS and Testudo](../stack/tools.md)):

- **SENS**: the Xsens reports its device and firmware; the Velodyne driver starts. The LiDAR spins up within
  ~10–15 s (the host watchdog sees the driver and sets it to 600 rpm), so the first point clouds come after
  that. The cameras report "RealSense Node Is Up!".
- **SYS**: `robot_state_publisher` publishes the URDF's static frames.

## Check that every topic arrives

```bash
diagnostics              # Testudo TUI with the robot config
```

Testudo checks the rate, latency and content of every topic and flags what's wrong. Never run
`testudo watch` without the robot config (`diagnostics`, `health` and `health_headless` pass it).

A few manual checks:

```bash
ros2 topic hz /velodyne_points          # ~10 Hz
ros2 topic hz /imu/data                 # ~400 Hz
ros2 topic hz /front_camera/camera/color/image_raw     # ~30 Hz
ros2 topic echo /gnss --once            # with full_sensors: a fix (status >= 0)
```

## Start the base

The base runs in **its own terminal**, so it can be stopped on its own:

```bash
bunker_only
```

It brings up the CAN interface, starts the Bunker driver and brings CAN down when stopped. Safe mode is on: the
driver forwards `/cmd_vel` only once the RC transmitter has proven to be on. Turn the RC on and **flick SWB to
RC and back to CAN** once. See [Bunker Pro base](../robot/base.md#safe-mode).

```bash
ros2 topic echo /bunker_status --once   # battery, both motor drivers, command_gate
```

## Look at the data

`sensors rviz:=true` opens the sensor view (LiDAR, camera clouds and images, TF). `full_navigation` and
`full_gps_navigation` open the navigation views. All views are in `jo_bringup/rviz/`.

## Stop

Ctrl-C in each terminal. 15 s after the last Velodyne driver ends, the LiDAR idles at 300 rpm with its lasers
off.
