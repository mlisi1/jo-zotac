# IMU noise and magnetometer

## IMU noise (Allan variance)

**Goal:** real values for GLIM's IMU noise parameters (`config_sensors.json`):

| Key | Meaning | Now |
|---|---|---|
| `imu_acc_noise` | accelerometer white-noise density [m/s²/√Hz] | 5.5e-3 |
| `imu_gyro_noise` | gyroscope white-noise density [rad/s/√Hz] | 1.0e-3 |
| `imu_bias_noise` | bias random walk | 1e-5 |
| `imu_int_noise` | integration noise (leave it) | 0.001 |

The current values come from a 3.2 h static recording (2026-09-30), inflated ×10 (GLIM's defaults were 0.05 and
0.02).

### Recording

1. Robot on a **solid, vibration-free floor**, powered, not moving; nobody touching or walking around it.
2. Let the IMU warm up ~15 min (bias drifts while it heats), or skip the start in processing.
3. Record **2–3 hours** at the operating rate (400 Hz): `record_calib imu_static <name>`.
4. No heavy jobs on the PC meanwhile (they add stamp jitter).

### Processing

```bash
python3 /home/ros/utils/calib/allan_variance.py <bag> --skip-start 900 --inflate 5
```

- It first checks completeness (samples vs duration × rate) and gaps: the Allan deviation assumes uniform
  sampling.
- It computes the overlapping Allan deviation per axis and reads off **N** (white noise, the −½ slope at
  τ = 1 s), **K** (bias random walk, the +½ slope at τ = 3 s; needs a long recording) and **B** (bias
  instability, for reference).
- Output: `allan.png`, `allan.csv`, `result.yaml`. **Look at the plot**: the slopes only mean something with a
  clear −½ region and (for K) a rising region. Temperature changes show as a bump or steep rise on the right.
- Same method as `allan_variance_ros` (ori-drs), which is ROS 1; running it once on the same bag is a good
  cross-check.

### Writing the result

GLIM takes one value per sensor; the script suggests `inflate × worst axis`. Use an inflate factor of **5–10**:
the Allan values describe a still sensor, and the tracked chassis adds vibration. Validate with GLIM's IMU check
([LiDAR-IMU](lidar.md#validating-with-glims-imu-check)) after changing them.

## Magnetometer

### Is it needed?

The filter profile is `General_RTK` (`mti_filter_option: 0`), which doesn't rely on the magnetometer, and the
EKFs don't use the IMU's yaw at all (only its yaw rate). So the magnetometer matters only if magnetic heading is
ever wanted (`GeneralMag_RTK`, option 2). Then it **must** be calibrated on the robot first.

### Hard and soft iron

- **Hard iron**: magnets and magnetized steel near the sensor add a constant offset: turning traces a circle
  shifted from zero.
- **Soft iron**: unmagnetized steel bends the field depending on direction: the circle becomes an ellipse.
- Both come from **the robot** (chassis, tracks, motors, batteries, cables), so the calibration is done with the
  Xsens mounted, in its final configuration. Fields that **change** in operation (motor currents) can't be
  calibrated.

### Calibrating with the Magnetic Field Mapper

Xsens' MFM (MT Software Suite) estimates hard and soft iron from a recording and writes them **into the
device**.

1. Everything mounted and powered as in operation.
2. Outdoors or a large room, a few metres from steel (cars, doors, reinforced concrete). Check the site first
   with `mag_check.py`: the field norm should stay constant while turning.
3. **Stop the ROS stack** (MT Manager needs the serial port). Connect MT Manager.
4. Choose **2D** calibration (rotation about the vertical axis: realistic for a ground robot; 3D needs full tilts).
5. Turn the robot **slowly on the spot**: ≥ 2 full turns, 20–30 s each, without stopping. Some tilt (a gentle
   slope, a plank under one track) improves it.
6. Accept only a good fit; **write the result to the device** (non-volatile).
7. Save the MFM files to `calibration/external/<date>_mfm/`.

### Checking: `mag_check.py`

```bash
record_calib mag <name>        # turn slowly on the spot, >= 2 full turns
python3 /home/ros/utils/calib/mag_check.py <bag>
```

It removes roll and pitch with the orientation from `/imu/data`, fits an ellipse to the horizontal field and
reports:

| Output | Good |
|---|---|
| hard-iron offset (% of radius) | < 5 % |
| soft-iron ratio (long/short axis) | < 1.05 |
| heading error, 95th percentile | < 3° |
| field-norm variation while turning | a few % |

It measures; it doesn't change the device. Run it before and after the MFM.

Redo the calibration after any hardware change near the IMU (battery, rack, steel, motors, cables) or when
`mag_check.py` no longer says OK. Magnetic declination is separate (location-dependent).
