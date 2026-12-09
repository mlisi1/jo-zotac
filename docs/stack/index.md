# Software stack

Everything runs in one Docker container (`jo-zotac`) on the robot PC, on ROS 2 Jazzy with CycloneDDS.

```mermaid
flowchart TB
  subgraph Sensors
    V["velodyne_driver<br/>/velodyne_points"]
    X["xsens_mti_node<br/>/imu/data, /gnss"]
    C["realsense x2<br/>/front_camera, /back_camera"]
    N["ntrip_client<br/>/rtcm"]
  end
  subgraph Localization
    G["GLIM<br/>/glim_ros/odometry/local"]
    VO["rgbd_odometry<br/>/visodom/odom"]
    E1["EKF odom<br/>/odometry/filtered in local mode<br/>/odometry/local in GPS mode<br/>odom to base_link"]
    NS["navsat_transform<br/>/odometry/gps"]
    E2["EKF map<br/>/odometry/global, map to odom"]
    HA["heading_alignment_node"]
  end
  subgraph Navigation
    NAV["Nav2<br/>planner, Graceful controller, costmaps"]
  end
  B["bunker_base<br/>/cmd_vel to CAN"]
  V --> G
  X --> G
  C --> VO
  G --> E1
  X -->|"yaw rate"| E1
  VO --> E1
  N --> X
  X -->|"/gnss"| NS
  E1 --> NS
  NS --> E2
  E1 --> E2
  HA -.->|"datum"| NS
  E1 --> NAV
  E2 --> NAV
  V --> NAV
  NAV -->|"/cmd_vel"| B
```


| Layer | Pieces | Page |
|---|---|---|
| Image | ROS 2 Jazzy desktop, CUDA 13.1, GLIM, RTAB-Map, drivers, tools | [Docker image](docker.md) |
| Bringup | one launch file with switches, and aliases for the usual combinations | [Bringup](bringup.md) |
| Localization | GLIM (LiDAR-inertial odometry), EKFs, navsat, heading alignment | [Localization](localization.md) |
| Navigation | Nav2 in the `odom` frame (local) or the `map` frame (GPS); missions | [Navigation and missions](navigation.md) |
| Data | bag recording profiles, GLIM maps, video export | [Recording and maps](recording.md) |
| Tools | DendROS (log grouping), Testudo (topic health) | [DendROS and Testudo](tools.md) |
| Experiments | new algorithms on trial, declared by a manifest, built into an overlay at container start | [Experiments](experiments.md) |

Two modes:

- **Local** (`full_navigation`): GLIM + one EKF in `odom`. GLIM publishes `map → odom`. Goals in `odom`.
- **GPS** (`full_gps_navigation`): two EKFs (odom and map) and navsat. GPS anchors `map`. Goals are lat/lon.
