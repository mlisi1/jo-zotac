# Cameras (D456)

Two Intel RealSense **D456**, one looking forward, one backward. Each gives colour, stereo depth, two IR
streams and its own IMU.

| | Front | Back |
|---|---|---|
| Serial | 318122300396 | 327522300913 |
| Namespace | `/front_camera/camera/...` | `/back_camera/camera/...` |
| Frame | `front_camera_link` | `back_camera_link` (yaw π) |
| Config | `jo_bringup/config/cameras/front_d455.yaml` | `.../back_d455.yaml` |

The config files still carry the old `d455` name; the cameras are D456.

## Streams

- Colour 1280×720 at 30 Hz; depth and IR 848×480 at 30 Hz.
- `enable_sync`, `align_depth` (depth aligned to colour), the camera's gyro and accelerometer on.
- Compressed depth uses **RVL** (`.camera.depth.image_rect_raw.compressedDepth.format: rvl`).
- Each driver is bound to its serial number, so the two can't swap.

Launch with `front_cam:=true` / `back_cam:=true` (both included in `full_sensors` and the navigation aliases).

## What it took to get 30 Hz

Both cameras now deliver every stream at 29.4–30 Hz. Three causes of frame drops were fixed:

1. **Host USB settings** (`host/`): USB3 link power management off on their ports, autosuspend off, usbfs buffer
   1000 MB, deep CPU idle states disabled. Without them: "Incomplete video frame detected".
2. **Reliable subscribers blocking the publisher**: RViz and the visual odometry subscribe best-effort.
3. **PNG compressed depth** of the unaligned depth ran in the camera's frame thread: switched to RVL.

`host/check_host_rules.sh` checks that both cameras are on USB 3 with link power management off.

## Uses

- Visual odometry (RTAB-Map `rgbd_odometry`, `/visodom/*`), fused by the EKFs as a differential input.
- Optional visual SLAM (`vslam:=true`), exported with `export_vslam`.
- Recording: `extract_videos <bag>` writes one mp4 per stream.
- The camera point clouds stay on (they are in the sensor view). They are not costmap observation sources yet.

Load: each camera driver takes about 110 % of a core, RTAB-Map's odometry about 160 %.
