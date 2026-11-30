# GNSS lever arm and track odometry

## GNSS antenna lever arm

`GNSS_LeverArm: [0.0, 0.0, 0.0]` in `jo_bringup/config/imu/xsens_mti_node.yaml` is only right if the antenna is
directly above the Xsens. To set it:

1. Measure from the **Xsens origin** to the **antenna phase centre** (antenna datasheet), in the **Xsens axes**.
   Note the device's RotSensor alignment when deciding which axes those are.
2. In `xsens_mti_node.yaml`:
   ```yaml
   GNSS_LeverArm: [x, y, z]   # metres, Xsens frame
   enable_deviceConfig: true  # ONE launch only: writes the device configuration
   ```
3. Launch once, check the log for the configuration being written, then set `enable_deviceConfig: false` again.
   While it is `true`, the yaml's output settings are written too (e.g. its 100 Hz rate instead of the device's
   400 Hz): check them before.
4. Add a `gps_link` to the URDF (with the maintainer) so `navsat_transform` can use the offset.

A GNSS without fix is an antenna, cable or sky-view problem, not a calibration one.

## Bunker track odometry

Optional: nothing fuses `/odom` today.

- **Scale:** drive 10 m straight (measured) and compare with the reported distance (`/odom`, or the per-track
  odometers in `/bunker_status`).
- **Effective track width:** 10 full turns on the spot; compare reported and real rotation. Tracks slip when
  turning, so the effective width is much larger than the geometric 0.6 m.
- If it's ever fused: generous covariances, especially for the yaw rate (`odom_cov.*` parameters of
  `bunker_base`).
