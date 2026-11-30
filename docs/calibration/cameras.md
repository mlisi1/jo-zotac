# Cameras

Do these with the **camera nodes stopped** (they hold the devices), inside the container.

## Firmware

```bash
rs-fw-update -l                                        # both cameras and their firmware
rs-fw-update -s <serial> -f <Signed_Image_UVC_...bin>  # update (never unplug during it)
```

Compare with the firmware recommended for the librealsense version in the image. Keep both cameras on the same
version.

## Depth: on-chip calibration and tare

In `realsense-viewer` (needs a display), per camera:

1. **On-Chip Calibration**: a flat, textured wall at 1–2 m; accept only if the health score improves.
2. **Tare Calibration**: fixes the absolute depth offset; needs a **measured distance** to a flat target.
3. Write the result to the device.

The factory calibration is usually fine; do this if depth looks warped or the scale is off.

Colour and IR intrinsics are factory-calibrated and published in `camera_info`: recalibrate only after lens
damage.

## Camera IMUs

Both D456 log "IMU Calibration is not available, default intrinsic and extrinsic will be used" at start. Their
gyro and accelerometer are on (`enable_gyro`, `enable_accel` in the camera yamls).

- If anything uses them (VIO, RTAB-Map with IMU): run Intel's `rs-imu-calibration.py` (librealsense
  `tools/rs-imu-calibration/`, needs `pyrealsense2`) once per camera; the result is stored in the camera.
- If nothing uses them, turning them off lightens the USB and CPU load.

## Cameras–LiDAR { #cameras-lidar }

Goal: the `base2front_camera` / `base2back_camera` joints (the `d456_camera` calls at the end of
`jo_description/urdf/d456.xacro`, CAD frame).

Tool: [direct_visual_lidar_calibration](https://github.com/koide3/direct_visual_lidar_calibration) (koide3, the
GLIM author), targetless.

### Recording

- Scenes with **strong structure** both sensors see: building corners, door frames, poles, stairs. No glass or
  plain walls.
- Several **static** 10–20 s recordings from different positions, or one **slow drive** (≤ 0.3 m/s) past
  structured scenery (the VLP-16 is sparse; the tool integrates it over time).
- `record_calib camera <name>`: both cameras' raw colour + `camera_info`, the LiDAR, `/tf_static`.
- The tool's image is ROS 2 Humble and may not read Jazzy bags: convert with `rosbags-convert` (to ROS 1) if it
  refuses.

### Running

```bash
docker run -it --rm --net host --gpus all -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix \
  -v $PWD/bags:/tmp/input_bags -v $PWD/calibration/external:/tmp/preprocessed \
  koide3/direct_visual_lidar_calibration:humble bash
# inside:
ros2 run direct_visual_lidar_calibration preprocess /tmp/input_bags/<bag> /tmp/preprocessed/<date>_dvlc_front -adv
ros2 run direct_visual_lidar_calibration initial_guess_manual /tmp/preprocessed/<date>_dvlc_front
ros2 run direct_visual_lidar_calibration calibrate /tmp/preprocessed/<date>_dvlc_front
ros2 run direct_visual_lidar_calibration viewer /tmp/preprocessed/<date>_dvlc_front
```

`-a` auto-detects topics (pass them explicitly if it picks the wrong camera), `-d` integrates the LiDAR
dynamically. The result is `calib.json` → `T_lidar_camera` (TUM), where "camera" is the **colour optical frame**.

### Converting to the URDF joint

The URDF needs `base_link → <camera>_link`; the tool gives `velodyne → <camera>_color_optical_frame`:

```
T_base_camlink = T_base_lidar · T_lidar_optical · T_optical_camlink
```

```bash
python3 /home/ros/utils/calib/extrinsics.py camera --camera front \
    --calib /home/ros/calibration/external/<date>_dvlc_front/calib.json --tf-bag <the calib_camera bag>
```

It prints the joint origin and its change against the current URDF. Without `/tf_static` in the bag, read
`ros2 run tf2_ros tf2_echo front_camera_color_optical_frame front_camera_link` while the camera runs and pass
`--optical-to-link x y z qx qy qz qw`. Repeat with `--camera back`.

(The script's help still mentions the old `front_depth.xacro` / `back_depth.xacro`; the cameras are now in
`d456.xacro`.)

**Check:** in RViz, the camera clouds and `/velodyne_points` should line up on walls and edges within a few cm at
3–5 m.
