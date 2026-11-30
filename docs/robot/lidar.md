# LiDAR (VLP-16)

A Velodyne VLP-16 on top of the rack: 16 beams over ±15° vertical, 360° horizontal, 10 Hz at 600 rpm. It is
GLIM's main sensor and the obstacle source of the costmaps.

| | |
|---|---|
| IP | `192.168.1.201` (static), web interface on port 80 |
| Data | UDP broadcast, port 2368 (packets), 8308 (position) |
| Speed | 600 rpm (stored in the sensor; the ROS driver never sets it) |
| Frame | `velodyne`, optical centre 1.078 m above the ground |
| Minimum range in practice | the lowest beam (−15°) reaches the ground ~3.6 m away: the robot is blind to low obstacles closer than ~3 m |

## Driver

The upstream `ros-drivers/velodyne` package, launched with its default VLP-16 parameters
(`velodyne-all-nodes-VLP16-launch.py`): `velodyne_driver_node` (packets), `velodyne_transform_node` (point
cloud), `velodyne_laserscan_node` (a 2D scan from one ring).

| Topic | Type | Rate |
|---|---|---|
| `/velodyne_packets` | `velodyne_msgs/VelodyneScan` | 10 Hz |
| `/velodyne_points` | `sensor_msgs/PointCloud2` | 10 Hz |
| `/scan` | `sensor_msgs/LaserScan` | 10 Hz |

The driver's `rpm` parameter (600) is only used to compute how many packets make one rotation. It must match
the speed stored in the sensor.

## Motor control: the LiDAR watchdog

The sensor spins at its stored speed from power-on, whether anything uses it or not. A **host** service,
`jo-lidar-watchdog`, controls it through the sensor's web API:

| State | Motor | Lasers |
|---|---|---|
| a `velodyne_driver_node` process runs (any container) | 600 rpm | on |
| at boot, and 15 s after the last driver ends | 300 rpm | off |

- It sees container processes because the containers run with `pid: host`. It doesn't care how the stack was
  started or stopped: clean shutdowns, crashes and killed containers are all covered, and so is the old stack.
- It re-reads the sensor every 5 s and corrects it (a manual change, or a sensor power cycle that brings back
  600 rpm).
- **Why 300 rpm, not 0:** at 0 rpm the motor controller holds the motor with a loud high-pitched whine (PWM).
  The sensor has no motor-off setting. 300 rpm with lasers off is quiet. Only cutting the LiDAR's power would
  save the remaining idle draw (a relay on its 12 V supply; not fitted).
- After a bringup starts, the first point clouds arrive ~10–15 s later (spin-up).

```bash
journalctl -u jo-lidar-watchdog -f                       # what it does
curl -s http://192.168.1.201/cgi/status.json             # motor rpm, laser state
curl -s http://192.168.1.201/cgi/settings.json           # stored settings
sudo systemctl stop jo-lidar-watchdog                    # to control the sensor by hand
```

The web API: `POST` `rpm=<n>` or `laser=on|off` to `http://192.168.1.201/cgi/setting`. The sensor's web page
exposes only rpm, laser, returns, field of view and network settings.

## Network note

The VLP-16 broadcasts its data. With CycloneDDS also sending multicast data on the same network, the LAN
saturated and `/velodyne_points` arrived ~1 s late (GLIM: "large time difference between points and imu").
Hence `AllowMulticast=spdp` in the DDS config: multicast for discovery only. See
[Computer and network](computer.md).
