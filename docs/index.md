---
title: Jo
hide:
  - navigation
  - toc
---

<div class="jo-hero" markdown>

<div class="jo-hero-art"><img src="assets/images/jo_render.png" alt="Jo, rendered from its URDF"></div>

# Jo

<p class="jo-tagline">The handbook of <strong>Jo</strong>, a tracked field robot built on an AgileX
Bunker Pro. How the hardware is put together, how the software stack on its PC works, how to
calibrate it, how to run it in the field, and why things are the way they are.</p>

[Get started :material-rocket-launch:](getting-started/index.md){ .md-button .md-button--primary }
[The robot :material-robot-industrial:](robot/index.md){ .md-button }
[For agents :material-robot:](agents.md){ .md-button }

<div class="jo-badges">
<span class="jo-badge">ROS 2 Jazzy</span>
<span class="jo-badge">GLIM (GPU)</span>
<span class="jo-badge">robot_localization</span>
<span class="jo-badge">Nav2</span>
<span class="jo-badge">RTK GNSS</span>
<span class="jo-badge">Docker + NVIDIA</span>
</div>

</div>

## What Jo is

| | |
|---|---|
| **Base** | AgileX Bunker Pro, tracked, driven over CAN |
| **Computer** | Zotac ZBOX with an NVIDIA RTX 3500 Ada (laptop-class GPU) |
| **LiDAR** | Velodyne VLP-16, 16 beams, 10 Hz |
| **IMU + GNSS** | Xsens MTi-680G, 400 Hz IMU, RTK corrections over NTRIP |
| **Cameras** | two Intel RealSense D456 (front, back), colour + depth + IR + IMU |
| **Software** | one Docker image (`jo-zotac`): every driver, GLIM, the EKFs, navsat, Nav2, RTAB-Map, tools |

Its simulator twin, [jo_sim](https://mlisi1.github.io/jo_sim/), exposes the **same ROS interface**
(topics, types, frames, rates), so the navigation stack runs unchanged on both. This repository is
the reference for that interface.

## Where to start

<div class="grid cards" markdown>

-   :material-rocket-launch: **[Getting started](getting-started/index.md)**

    Install the robot PC, start the sensors, run a field session.

-   :material-robot-industrial: **[The robot](robot/index.md)**

    Each piece of hardware: what it is, how it's connected, what it publishes, its quirks.

-   :material-layers-triple: **[Software stack](stack/index.md)**

    The Docker image, the bringup, localization (GLIM + EKF + GPS), navigation, recording, tools.

-   :material-tune-variant: **[Calibration](calibration/index.md)**

    Sensor extrinsics, IMU noise, magnetometer, cameras: procedures and where each value lives.

-   :material-hammer-wrench: **[Operations](operations/index.md)**

    Troubleshooting and the limits you should know about before trusting the robot.

-   :material-book-open-variant: **[Reference](reference/index.md)**

    Topics and frames, launch arguments, aliases, configuration files, the Bunker's CAN protocol.

</div>

## Repositories

| Repository | What it holds |
|---|---|
| [`jo-zotac`](https://github.com/mlisi1/jo-zotac) | this handbook, the Docker image, `jo_bringup`, host setup, tools |
| [`jo_description`](https://github.com/mlisi1/jo_description) (submodule) | the URDF: Jo's real frames, from CAD |
| [`jo_navigation`](https://github.com/mlisi1/jo_navigation) (submodule) | GLIM configs, EKFs, navsat, Nav2, missions, heading alignment |
| [`glim_ros2`](https://github.com/mlisi1/glim_ros2) | the GLIM ROS 2 node (fork) used by the stack |
| [`ugv_sdk`](https://github.com/mlisi1/ugv_sdk), [`bunker_ros2`](https://github.com/mlisi1/bunker_ros2) | the Bunker driver (forks with Jo's fixes) |
| [`DendROS`](https://github.com/mlisi1/DendROS), [`testudo`](https://github.com/mlisi1/testudo) | log grouping/colouring and topic-health tools |
| [`jo_sim`](https://github.com/mlisi1/jo_sim) | the Gazebo simulator with the same interface |

All work happens on the `dev` branches; `main` is the release branch.
