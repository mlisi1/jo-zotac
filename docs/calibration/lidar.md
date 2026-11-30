# LiDAR and LiDAR-IMU

## Consistency check

The LiDAR–IMU transform exists in two places:

| Where | Used by |
|---|---|
| GLIM `config_sensors.json` → `T_lidar_imu` | GLIM |
| URDF (`base2lidar`, `base2imu` joints) | everything that goes through TF: RViz, costmaps, EKFs |

They must agree. After every change to either:

```bash
python3 /home/ros/utils/calib/extrinsics.py check     # CONSISTENT: < 5 mm and < 0.05 deg
```

**Today:** consistent. Both have an identity rotation and the CAD translation (IMU 5.1 cm behind and 37.5 cm
below the LiDAR origin). The rotation hasn't been measured since the IMU fix: a standing bag showed IMU pitch
+2.7° vs a LiDAR floor fit of +0.6°, so a ~2° LiDAR–IMU tilt is possible. A `record_calib motion` bag with
`lidar_imu_rotation.py` will tell.

## base_link–LiDAR { #base_link-lidar }

Goal: the `base2lidar` joint, from `lidar_cad_x/y/z` in `jo_description/urdf/velodyne.xacro` (the joint's
rotation is identity today).

### Roll, pitch, height: floor-plane fit

1. Park on a **flat, open floor**: nothing within 3–4 m (the lowest beam reaches the floor ~3.6 m away), no
   ramps.
2. Record ~10 s standing still: `record_calib floor <spot>`.
3. `python3 /home/ros/utils/calib/floor_plane.py <bag>`: it accumulates 50 scans, keeps points near the expected
   floor (±0.3 m around the URDF's LiDAR height), fits a plane (RANSAC + SVD), and prints the LiDAR roll, pitch
   and height (`lidar_cad_z` = height above the floor) next to the URDF's values.
4. It measures the LiDAR's tilt relative to the floor the robot stands on, so a sloped but flat floor is fine.
   What breaks it: tracks on something that isn't that plane (a cable, a mat), or a floor not flat out to ~10 m.
5. Repeat at **3–4 spots**, plus 90° and 180° turns at one spot. Use the median of the spots that agree; headings
   differing by > 0.5° mean the spot isn't flat.

The CAD height (`lidar_cad_z` 1.0777 m) agrees with the floor fits of September 2026 (1.05–1.07 m).

### Yaw: straight-line drive

The floor says nothing about yaw.

1. Mark straight lines of ≥ 5–10 m.
2. Start GLIM (for `/glim_ros/odom`) and `record_calib motion straight_<name>`.
3. Drive each line straight, **forwards and backwards**, several times.
4. `python3 /home/ros/utils/calib/straight_drive_yaw.py <bag>`: it finds the straight segments (speed > 0.15 m/s,
   yaw rate < 0.05 rad/s, ≥ 5 m), compares the direction of travel with the IMU heading, averages forward and
   backward runs, and prints the IMU yaw on the robot (`imu_yaw` in `imu.xacro`) and the LiDAR yaw.
5. Change the URDF only for a result **consistent across runs and above ~0.5°**.

### x, y

Tape measure from the `base_link` reference to the spin axis, or take them from CAD.

## LiDAR–IMU { #lidar-imu }

Goal: GLIM's `T_lidar_imu` (and matching URDF joints), plus `imu_time_offset`. **The most important calibration
for GLIM.**

### Translation

From CAD or a tape measure. 1–2 cm error is fine: GLIM is much less sensitive to it than to rotation and timing.

### Rotation: why it's hard on a ground robot

Driving on flat ground rotates the robot only about its vertical axis. Motion-based calibration needs rotation
about several axes.

**Option A (best): the rack off the robot, LI-Init.** If the rack with the VLP-16 and the Xsens comes off as one
piece: power both sensors off the robot, and record 60–90 s while rotating the rack vigorously about all three
axes in a structured room (`record_calib motion rack_<name>`). Run
[LI-Init](https://github.com/hku-mars/LiDAR_IMU_Init) (ROS 1: convert the bag with `rosbags-convert`, run in a
noetic container). Check the direction of its result; invert it if it's `T_imu_lidar`.

**Option B: on the robot, `lidar_imu_rotation.py`.**

1. Record 2–3 min with **lots of rotation**: turns on the spot both ways, figure-eights, anything that tilts the
   robot (a kerb, a ramp, a plank under one track), in a structured area (walls within ~20 m):
   `record_calib motion rot_<name>`.
2. `python3 /home/ros/utils/calib/lidar_imu_rotation.py <bag>`:
   - LiDAR-only motion: point-to-plane ICP between consecutive scans (deskewed), **no IMU**;
   - IMU motion: the gyro integrated over the same intervals;
   - time offset: the shift that best matches the rotation **magnitudes** (independent of the unknown rotation),
     reported in GLIM's convention;
   - rotation: Wahba/Kabsch fit of the IMU rotations onto the LiDAR rotations;
   - observability: if the motion excited essentially one axis (flat ground), only the tilt is estimated and the
     yaw is kept;
   - output: the new `T_lidar_imu` (translation kept), the offset, residuals, `lidar_imu.png`.
3. A second opinion: [GRIL-Calib](https://github.com/Taeyoung96/GRIL-Calib) (ROS 1, for ground robots).

### Validating with GLIM's IMU check

GLIM periodically compares its IMU prediction with the LiDAR result and logs, e.g.:

```
[odom] [warning] IMU prediction is not good.
[odom] [warning] IMU better ratios rot=0.95, trans=0.30, vel=0.45
```

"Better ratio" = the fraction of frames where the IMU prediction beats the no-IMU one. With a correct calibration
all three are high (≳ 0.8) and the warning disappears. Compare on the **same bag** before and after a change.

### Time offset

- GLIM adds `imu_time_offset` (seconds, `config_ros.json`) to every IMU stamp. IMU data late relative to the
  LiDAR → negative offset. `lidar_imu_rotation.py` reports it in that convention.
- With the USB latency fix the residual is ~1–3 ms. Set a value only if it's **consistent across recordings and
  > 2 ms**; otherwise keep 0. `points_time_offset` stays 0.

### Writing the result

1. `jo_navigation/config/glim/glim_config_bunker/config_sensors.json` → `T_lidar_imu` (TUM, IMU → LiDAR). With the
   maintainer's OK.
2. URDF: keep `base2lidar` and derive the IMU joint: `python3 /home/ros/utils/calib/extrinsics.py
   imu-from-lidar` prints the `imu.xacro` values. With the maintainer's OK.
3. `extrinsics.py check` must say `CONSISTENT`.
