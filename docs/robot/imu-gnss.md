# IMU and GNSS (Xsens)

An Xsens **MTi-680G** (model MTi-680G-8A1G6, firmware 1.12.0): a 6-axis IMU with an onboard Kalman filter, a
magnetometer, and a GNSS receiver that takes RTK corrections. Connected over USB serial (FTDI).

## Device settings

Stored **in the device**:

| Setting | Value |
|---|---|
| Filter profile | `General_RTK` (`mti_filter_option: 0`) |
| Outputs | quaternion, acceleration, angular rate at **400 Hz**; magnetometer 100 Hz; GNSS 4 Hz |
| Alignment | RotSensor yaw set so that x points forward (see below) |
| Option flags | 0x200 |

The driver config (`jo_bringup/config/imu/xsens_mti_node.yaml`) has `enable_deviceConfig: false`, so the
yaml's output settings (e.g. `output_data_rate: 100`) are **never written** to the device: it keeps running at
400 Hz, which is what's wanted. `pub_transform: false` (TF comes from the URDF).

```bash
xsens_settings                          # read the stored settings (stop the Xsens driver first)
xsens_settings --set-rotsensor R P Y    # write the RotSensor alignment, degrees
```

## The 90° mounting

The unit is **physically mounted rotated by 90°**: for over a year `/imu/data` had y as robot-forward and x as
robot-right. A misleading label caused it; the manual's figure is clear (+X points away from the connectors, +Y
to the left when facing them, and the connectors face the robot's left). It was found on 2026-11-24 and fixed
**in the device** with RotSensor, so `/imu/data` is now in the robot frame (forward = +x, z up). The URDF
`base2imu` joint and GLIM's `T_lidar_imu` needed no change.

If the unit is ever remounted, check with a short drive: forward acceleration must show on `+acc.x`, with
`acc.y` ≈ 0.

## Topics

| Topic | Content |
|---|---|
| `/imu/data` | orientation (filter), angular rate, linear acceleration, 400 Hz, frame `imu_link` |
| `/imu/mag` | magnetometer, 100 Hz |
| `/filter/*` | the onboard filter's outputs (quaternion, euler, velocity, position) |
| `/gnss` | `sensor_msgs/NavSatFix`, 4 Hz |
| `/nmea` | NMEA sentences (GGA quality: 1 single, 2 DGPS, 4 RTK fixed, 5 RTK float) |
| `/rtcm` | RTCM corrections from the NTRIP client to the receiver |

The orientation's covariances are all zero (driver setting); Testudo's IMU-008 check is hidden for that. The
EKFs use **only the yaw rate** from the IMU (see [Localization](../stack/localization.md)): the filter's yaw is
not reliable on the robot (magnetic disturbance, no GNSS heading at standstill).

## RTK over NTRIP

`gnss:=true` (included in `full_sensors` and `full_gps_navigation`) starts the NTRIP client, which needs
internet and the credentials in `.env`. The launch fills them into a temporary copy of
`config/imu/ntrip-param.yaml`.

- The NTRIP client logs its password at connect (INFO). Start bag recordings after it has connected.
- RTK **fixed** needs open sky. Under trees the receiver stays at float or single, and positions can be off by
  tens of centimetres.

## Magnetometer

`General_RTK` doesn't rely on the magnetometer. If magnetic heading is ever needed (`GeneralMag_RTK`), the
magnetometer must be calibrated on the robot first; see [IMU noise and magnetometer](../calibration/imu.md).
