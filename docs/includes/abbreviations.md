*[GLIM]: GPU-accelerated LiDAR-IMU mapping and localization (koide3/glim), Jo's odometry and SLAM
*[EKF]: Extended Kalman filter (robot_localization), fuses GLIM and the IMU
*[TF]: ROS transform tree
*[DDS]: Data Distribution Service, the ROS 2 middleware (CycloneDDS here)
*[URDF]: Unified Robot Description Format
*[ENU]: East-north-up axis convention
*[GNSS]: Global navigation satellite system (GPS, Galileo, BeiDou, ...)
*[RTK]: Real-time kinematic: centimetre-level GNSS using corrections from a base station
*[NTRIP]: Networked Transport of RTCM via Internet Protocol: how RTK corrections reach the robot
*[RTCM]: The message format of GNSS corrections
*[CAN]: Controller Area Network, the bus between the PC and the Bunker base
*[Nav2]: The ROS 2 navigation stack
*[MCAP]: The bag file format used by the recorders
*[VSLAM]: Visual SLAM (RTAB-Map with the cameras)
*[RC]: The Bunker's radio remote control (transmitter)
*[SWB]: The RC switch that selects who drives the Bunker: up = CAN (the PC), middle = RC
