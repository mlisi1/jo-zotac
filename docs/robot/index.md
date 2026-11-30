# The robot

Jo is an AgileX **Bunker Pro** tracked base carrying one **rack** that holds everything else: every sensor,
the GNSS antenna and the Zotac PC. Everything the robot does in software runs on that PC, in one Docker container.

```mermaid
flowchart LR
  subgraph Rack["Rack: sensors and PC"]
    L["Velodyne VLP-16"]
    X["Xsens MTi-680G<br/>IMU + GNSS"]
    A(("GNSS antenna"))
    CF["RealSense D456<br/>front"]
    CB["RealSense D456<br/>back"]
    PC["Zotac ZBOX<br/>RTX 3500 Ada"]
  end
  B["Bunker Pro<br/>base controller"]
  RC(("RC transmitter"))
  L -->|"Ethernet, UDP 2368"| PC
  X -->|"USB serial, 400 Hz"| PC
  A --> X
  CF -->|"USB3"| PC
  CB -->|"USB3"| PC
  PC -->|"CAN 500 kbit/s"| B
  RC -.->|"radio"| B
  PC -.->|"NTRIP over internet"| X
```

| Part | Model | Connection | Page |
|---|---|---|---|
| Base | AgileX Bunker Pro, two tracks, one motor driver each | CAN (USB-CAN adapter, `can0`, 500 kbit/s) | [Bunker Pro base](base.md) |
| LiDAR | Velodyne VLP-16 | Ethernet, `192.168.1.201` | [LiDAR](lidar.md) |
| IMU + GNSS/INS | Xsens MTi-680G (RTK via NTRIP) | USB serial (FTDI) | [IMU and GNSS](imu-gnss.md) |
| Cameras | 2 × Intel RealSense D456 (front, back) | USB 3 | [Cameras](cameras.md) |
| Computer | Zotac ZBOX, NVIDIA RTX 3500 Ada | — | [Computer and network](computer.md) |

## Size

| | |
|---|---|
| Envelope (tracks included) | 1.080 m long, 0.785 m wide, 0.454 m to the top deck |
| Track centrelines | 0.600 m apart |
| Chassis mass (URDF) | 140 kg |
| LiDAR optical centre | 1.078 m above the ground |

All positions are in [Frames and dimensions](frames.md). They come from the CAD model and measurements; the
URDF in `jo_description` is the single source for them.
