# Docker image

`docker/Dockerfile` builds the image `jo-zotac` from `osrf/ros:jazzy-desktop-full`. Workspace `/home/ros`,
user `ros` (uid 1000, passwordless sudo, group `dialout`).

## What's built in

| Component | Source | Pinned by |
|---|---|---|
| CUDA 13.1 (dev packages) | NVIDIA's apt repo | `CUDA_VERSION` |
| GTSAM 4.3, iridescence | koide3's PPA | — |
| `gtsam_points` (CUDA) | `koide3/gtsam_points` from source | `GTSAM_POINTS_REF`, `CUDA_ARCHS` (89) |
| RTAB-Map + `rtabmap_ros` | `introlab`, the same commits as jo_sim | `RTABMAP_REF`, `RTABMAP_ROS_REF` |
| GLIM core | `koide3/glim` + local patch `docker/patches/glim_relin_velocity.patch` | `GLIM_REF` (`1a197c9`) |
| Velodyne, Xsens + NTRIP | `ros-drivers/velodyne`, `mlisi1/Xsens_MTi_ROS_Driver_and_Ntrip_Client` (`ros2`) | unpinned |
| Bunker driver | `mlisi1/ugv_sdk`, `mlisi1/bunker_ros2` (`dev`) | `UGV_SDK_REF`, `BUNKER_ROS2_REF` |
| GLIM ROS node | `mlisi1/glim_ros2` (`dev`) | `GLIM_ROS_REF` |
| DendROS | `mlisi1/DendROS` | `DENDROS_VERSION` (release) |
| Testudo | `mlisi1/testudo` | `TESTUDO_VERSION` |
| apt | Nav2 (selected packages), robot_localization, realsense2, plotjuggler, ffmpeg, xclip, ... | — |

Why the GLIM patch: it adds `odometry_estimation.isam2_relinearize_thresh_velocity` (a separate iSAM2 relinearization
threshold for the velocity variables, 0.5 in `glim_config_bunker`). See [Decisions](../decisions.md). Remove it once
upstream GLIM supports per-type thresholds; a `GLIM_REF` bump must check that the patch still applies.

Why `gtsam_points` from source: GLIM's current master needs `IndexedSlidingWindow::has_index`, newer than the
PPA's 1.2.2. CUDA, GTSAM, `gtsam_points`, GLIM and `glim_ros2` are kept in sync with jo_sim's image.

Apt changes need the maintainer's OK.

## Layer order

Layers go from the most stable and expensive to the most often changed and cheap. Docker reuses every layer above
the first one that changed, so bumping a fork's ref rebuilds only the tail (minutes, small downloads):

1. apt packages (one layer)
2. user
3. CUDA repo, PPA packages
4. `gtsam_points` (CUDA build)
5. **RTAB-Map** (~20 min; one package at a time, 6 make jobs: building all at once runs out of 32 GB RAM)
6. GLIM core
7. Velodyne, Xsens
8. Bunker (`ugv_sdk`, `bunker_ros2`)
9. `glim_ros2`
10. DendROS, Testudo
11. experiments' apt packages (the `apt:` lists of the [experiment](experiments.md) manifests, extracted by the
    `exp_apt` build stage)
12. `.bashrc`, entrypoint

Each `ARG` is declared right before the layer that uses it: BuildKit passes every declared `ARG` to all later
`RUN`s, so a changed value rebuilds everything after its declaration and nothing before. RTAB-Map comes after the
GTSAM layer on purpose: it builds its GTSAM-based optimizer when GTSAM is installed.

`compose.yaml` passes only `CUDA_ARCHS`; the refs are Dockerfile defaults. Override one with
`docker compose build --build-arg GLIM_ROS_REF=<commit>`.

## Mounted, not built

`jo_bringup`, `jo_description`, `jo_navigation` and `docker/utils` are mounted into the container. At every
start, `docker/entrypoint.sh`:

1. brings up `can0` at 500 kbit/s (if the adapter is there);
2. makes the mounted output folders writable (`/saved_maps`, `bags`, `calibration`);
3. `colcon build --symlink-install` of the three packages;
4. sources them;
5. builds the [experiments](experiments.md) listed in `$JO_EXPERIMENTS` into the overlay `experiments/.ws/`
   (`jo_exp build`; a broken one is reported and skipped) and sources it;
6. `exec`s the command.

So launch files, configs, URDF and aliases change with a container **restart** (or a new shell for aliases).
Only `docker/Dockerfile` and `docker/entrypoint.sh` need `docker compose build`.

## Rebuild cheat sheet

| You changed | Do |
|---|---|
| a launch file, config, URDF, `docker/utils` | `docker compose restart` (aliases: a new shell) |
| a pinned ref (fork, Testudo) | `docker compose build && docker compose up -d` (tail only) |
| an experiment's `apt:` list | `docker compose build && docker compose up -d` (tail only) |
| apt packages, CUDA, `gtsam_points` | full rebuild, ~1–2 h, several GB |
