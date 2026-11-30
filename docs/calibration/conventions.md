# Conventions

## Axes

All robot frames follow REP-103: **x forward, y left, z up**, right-handed. URDF angles are radians, as
`rpy` = roll (about x), pitch (about y), yaw (about z), applied as `R = Rz(yaw)·Ry(pitch)·Rx(roll)`.

## Where the origins are

Always measure to the **frame origin**, not to the middle of a housing.

| Frame | Origin | Axes |
|---|---|---|
| `base_link` | on the top deck (0.454 m above the ground), centred on the upper shell | REP-103 |
| `velodyne` | on the spin axis, **37.7 mm above the bottom mounting face** (optical centre, VLP-16 manual) | z up the spin axis; x forward, away from the cable exit |
| `imu_link` | the Xsens accelerometer origin (MTi 600-series manual, mechanical drawing) | the device's axes **after RotSensor**: x forward, z up |
| `*_camera_link` | the D456 depth reference (left IR imager, front face) | REP-103; each stream has an `*_optical_frame` (z forward, x right, y down) |

The xacro files hold positions as **CAD coordinates** (`lidar_cad_x/z`, `imu_cad_x/z`, ...) and convert them to
`base_link` with `cad2base_x = 0.038`, `cad2base_z = 0.454`. In CAD coordinates z is the height above the
ground.

## Measuring translations

1. Pick **one** reference point (the `base_link` origin, or a chassis corner with a known position).
2. Measure x, y, z from it to each sensor origin, along the robot's axes.
3. Take differences for sensor-to-sensor offsets: more accurate than measuring between sensors. About 1 cm is
   enough for every step.

## GLIM's transform format

GLIM uses TUM order `[x, y, z, qx, qy, qz, qw]`, and `T_lidar_imu` transforms points **from the IMU frame into
the LiDAR frame**:

```
p_lidar = T_lidar_imu · p_imu
```

So its translation is the **IMU origin in LiDAR coordinates**. Many tools print the opposite (`T_imu_lidar`,
"LiDAR to IMU"): invert it first.

## Conversions

`docker/utils/calib/calib_common.py` has `tum_to_mat`, `mat_to_tum`, `xyz_rpy_to_mat`, `mat_to_xyz_rpy`. For
quick interactive use:

```python
import numpy as np
from scipy.spatial.transform import Rotation as R

R.from_euler("xyz", [roll, pitch, yaw]).as_quat()           # URDF rpy (rad) -> [qx, qy, qz, qw]
R.from_quat([qx, qy, qz, qw]).as_euler("xyz", degrees=True)  # quaternion -> URDF rpy, degrees

def invert(T):                       # TUM [x y z qx qy qz qw]
    r = R.from_quat(T[3:]).inv()
    return list(-r.apply(T[:3])) + list(r.as_quat())

def compose(T_ab, T_bc):             # T_a_c = T_a_b * T_b_c
    rab = R.from_quat(T_ab[3:])
    return list(rab.apply(T_bc[:3]) + np.array(T_ab[:3])) + list((rab * R.from_quat(T_bc[3:])).as_quat())
```

scipy's lowercase `"xyz"` means extrinsic x→y→z rotations, which equals URDF's `Rz·Ry·Rx`.
