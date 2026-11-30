# Glossary

| Term | Meaning |
|---|---|
| **Bunker Pro** | AgileX's tracked base: Jo's chassis |
| **CAD frame** | the coordinates of the CAD model; the xacro files store sensor positions in it (z = height above the ground) |
| **command gate** | the Bunker driver's safe-mode decision whether `/cmd_vel` reaches the base |
| **datum** | navsat's reference: the lat/lon and heading of the `map` origin; set by the heading alignment |
| **DendROS** | the `ros2` wrapper that groups and colours launch output |
| **EKF** | extended Kalman filter (`robot_localization`): fuses GLIM, the IMU's yaw rate and visual odometry; in GPS mode a second one fuses GPS |
| **GLIM** | GPU-accelerated LiDAR-inertial odometry and mapping (koide3) |
| **heading alignment** | a short straight drive that measures the map's heading from the GPS course |
| **jo_sim** | Jo's Gazebo simulator, with the same ROS interface |
| **LiDAR watchdog** | the host service that spins the VLP-16 up only while a driver runs |
| **NTRIP** | the protocol that brings RTK corrections from a caster over the internet |
| **RotSensor** | the Xsens's stored sensor alignment; rotates its output axes into the robot frame |
| **RTK fixed / float** | GNSS with corrections: fixed is centimetre-level (GGA quality 4); float is a weaker solution (5) |
| **RVL** | a fast lossless depth-image compression |
| **safe mode** | the Bunker driver forwards `/cmd_vel` only once the RC proved to be on |
| **SWB** | the RC switch that selects who drives: up = CAN (the PC), middle = RC |
| **Testudo** | topic-health diagnostics (rates, latency, content, TF, nodes) |
| **`T_lidar_imu`** | GLIM's LiDAR–IMU transform (maps IMU-frame points into the LiDAR frame) |
| **VLP-16** | Velodyne's 16-beam LiDAR |
