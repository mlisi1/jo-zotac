# Where values live

## Every calibrated value

| Quantity | File | Key |
|---|---|---|
| base → LiDAR | `jo_description/urdf/velodyne.xacro` | `lidar_cad_x/y/z` (CAD frame) |
| base → IMU | `jo_description/urdf/imu.xacro` | `imu_cad_x/y/z`, `imu_yaw` |
| base → cameras | `jo_description/urdf/d456.xacro` | the `d456_camera` calls at the end (`x`, `y`, `z`, `yaw`, CAD frame) |
| CAD → base_link | `jo_description/urdf/robot_core.xacro` | `cad2base_x`, `cad2base_z` |
| LiDAR ← IMU (GLIM) | `jo_navigation/config/glim/glim_config_bunker/config_sensors.json` | `T_lidar_imu` |
| IMU noise (GLIM) | same file | `imu_acc_noise`, `imu_gyro_noise`, `imu_int_noise`, `imu_bias_noise` |
| time offsets (GLIM) | `.../config_ros.json` | `imu_time_offset`, `points_time_offset` |
| GNSS lever arm | `jo_bringup/config/imu/xsens_mti_node.yaml` | `GNSS_LeverArm` (+ `enable_deviceConfig` once) |
| Xsens filter profile | same file | `mti_filter_option` |
| Xsens axes | **in the device** | RotSensor (`xsens_settings --set-rotsensor`) |
| magnetometer hard/soft iron | **in the device** | Magnetic Field Mapper |
| camera depth / IMU calibration | **in the camera** | realsense-viewer / `rs-imu-calibration` |

Rules:

- The URDF and GLIM must **agree** on LiDAR–IMU (`extrinsics.py check`).
- GLIM's `publish_imu2lidar` stays `false`: TF comes from the URDF.
- URDF and GLIM robot config change only with the maintainer.

## Validation checklist

With the full stack running, after any calibration change:

- [ ] `extrinsics.py check` → `CONSISTENT`.
- [ ] GLIM: no "IMU prediction is not good" warning after a few minutes of driving; better ratios ≳ 0.8.
- [ ] GLIM map of a loop: walls single and sharp, floor flat (no bowl or tilt).
- [ ] `floor_plane.py` on a fresh floor bag: roll/pitch ≈ 0 relative to the URDF, height matches.
- [ ] RViz, fixed frame `base_link`: LiDAR floor points at z ≈ −0.454 and level.
- [ ] Camera clouds and `/velodyne_points` agree within a few cm at 3–5 m, both cameras.
- [ ] Standing still 60 s: `/odometry/local` doesn't drift.
- [ ] Turning on the spot: the map doesn't smear.
- [ ] `mag_check.py` → OK (only if magnetic heading is used).
- [ ] Outdoors with a fix: the GPS track matches GLIM's without a sideways offset when turning (lever arm).

## Keeping calibration data

1. **One source per value** (the table above). Where the same transform is in two places, one is derived from the
   other and a check confirms they agree.
2. **Results are versioned with the code.** A commit that changes a calibrated value says so
   (`calib: LiDAR pitch -1.2 deg from floor fit`).
3. **Every run is self-describing and kept**: what came out, from which data, how (script, version, options),
   under which conditions.
4. **Raw data is referenced, not committed**: calibration bags stay in `bags/` (`calib_<profile>_<name>`), backed up
   separately; don't delete the ones behind values in use.
5. **"Measured" and "applied" are separate**: `calibration/runs/` holds every measurement, the URDF and configs
   hold what's applied.
6. **A hardware change invalidates**: remounting a sensor, steel near the IMU, a firmware update → redo the
   affected calibrations.

Layout (`calibration/` at the repo root, mounted at `/home/ros/calibration`; contents gitignored):

```
calibration/
├── runs/        # one folder per processing run: <time>_<step>__<bag>/ (result.yaml, meta.yaml, plots)
└── external/    # outputs of external tools: <date>_mfm/, <date>_dvlc_front/, <date>_li_init/
```

## Applied so far

| Date | Step | Result | Applied |
|---|---|---|---|
| 2026-09-30 | IMU noise, 3.2 h static | N gyro 8.2–9.9e-5 rad/s/√Hz, N acc 4.2–5.5e-4 m/s²/√Hz | ×10: `imu_acc_noise` 5.5e-3, `imu_gyro_noise` 1.0e-3 |
| 2026-11-16 | URDF from CAD | all sensor positions | `jo_description` `88a2aac` |
| 2026-11-24 | Xsens axes | the unit is mounted 90° off | RotSensor in the device; navsat `yaw_offset` 0 |
