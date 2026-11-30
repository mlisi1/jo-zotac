# Install the robot PC

Once per PC (or after a reinstall). The robot PC is a Zotac ZBOX (Ubuntu host) with an NVIDIA GPU; everything
ROS-related runs in the container.

## 1. Docker and the NVIDIA runtime

- Docker Engine ([guide](https://docs.docker.com/engine/install/ubuntu/)), usable without root
  ([post-install](https://docs.docker.com/engine/install/linux-postinstall/)), **Docker Compose ≥ 2.24**
  (`env_file` with `required: false`).
- The NVIDIA driver and the
  [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html).

## 2. The repository

```bash
git clone --recursive https://github.com/mlisi1/jo-zotac.git
cd jo-zotac && git checkout dev && git submodule update --init
```

`--recursive` brings the two submodules, `jo_description` and `jo_navigation`.

## 3. Host settings

On the **host**, not in the container:

```bash
sudo bash host/install_host_rules.sh
bash host/check_host_rules.sh          # read-only; exit code = number of failed checks
```

This installs (details in [Computer and network](../robot/computer.md)):

- udev rules: Xsens USB latency 1 ms, USB autosuspend off, USB3 link power management off on the cameras;
- a larger usbfs buffer (1000 MB) for the cameras;
- `jo-cpu-idle.service`: disables CPU idle states with > 100 µs exit latency;
- `jo-lidar-watchdog.service`: the LiDAR runs at full speed only while a driver uses it.

Without the first three, the cameras drop frames ("Incomplete video frame detected") and the IMU samples
arrive in bursts.

## 4. NTRIP credentials (RTK only)

RTK GNSS needs an NTRIP account. Put it in `.env` next to `compose.yaml` (gitignored, optional, **never
commit it**):

```bash
NTRIP_USERNAME=...
NTRIP_PASSWORD=...
```

## 5. Build and start

```bash
docker compose up -d --build
docker compose exec jo-zotac bash
```

The first build compiles CUDA `gtsam_points`, RTAB-Map and GLIM: about 1–2 hours and several GB of downloads.
Later builds reuse the cached layers (see [Docker image](../stack/docker.md)).

The GPU target is `CUDA_ARCHS=89` (RTX 3500 Ada). Another GPU needs `CUDA_ARCHS` in `.env` (`all-major` works
for any GPU but builds slower).

!!! note "The robot runs two checkouts"
    During the transition to the new stack, the robot has the old `main` checkout and a side-by-side clone
    `~/jo-zotac-dev` (image `jo-zotac:dev` through a local `compose.override.yaml`, project
    `-p jo-zotac-dev`). Commands for the new stack then read
    `docker compose -p jo-zotac-dev ...`.

## Updating

```bash
git pull --recurse-submodules
docker compose up -d --build       # only if docker/Dockerfile or docker/entrypoint.sh changed
docker compose restart             # otherwise: the entrypoint rebuilds the mounted packages
```

`jo_bringup`, `jo_description`, `jo_navigation` and `docker/utils` are mounted into the container: launch
files, configs, URDF and aliases change without rebuilding the image. Open a new shell for alias changes.
