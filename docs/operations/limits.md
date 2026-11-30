# Known limits

Things that don't work, or work only partly, and were accepted or deferred.

## Safety

- **Bunker safe mode can't detect an RC turned off while SWB is in CAN.** The base reports nothing in that case,
  so `/cmd_vel` stays enabled. It catches an RC never turned on, an RC lost while SWB is in RC, and CAN frames
  stopping. Switch SWB to RC before putting the transmitter down. ([Bunker Pro base](../robot/base.md#safe-mode))
- **After an RC loss the base latches error 0x0004**; safe mode stays blocked until it's cleared on the base.
- **The heading alignment drive has no obstacle avoidance** (open-loop straight drive).
- **The LiDAR doesn't see low obstacles closer than ~3 m** (lowest beam −15°).

## Navigation

- **Local costmap (GPS config) marks sloped ground 3–4.5 m away as lethal** and never clears it. The robot can end
  up inside lethal cells. Proposed fix (2D ObstacleLayer, higher minimum height) not applied for now.
- **Camera depth isn't a costmap source** (defined, not enabled; deferred).
- **Waypoint pause** of 3 s at every GPS waypoint (`waypoint_pause_duration`).
- **GPS waypoint accuracy depends on RTK**: with float, tens of centimetres.

## Sensors and data

- **The NTRIP client logs its password at INFO** at connect. Start recordings after it has connected; a bag from
  bringup start would contain it. Fix deferred.
- **The Xsens publishes all-zero covariances** (hidden in Testudo as IMU-008).
- **The LiDAR idles at 300 rpm, not off**: the sensor has no motor-off setting and 0 rpm whines. Removing the idle
  draw needs a relay on its supply.
- **Bunker light fields are meaningless** (no lights on the Bunker Pro).
- **Bunker status values not yet verified**: left/right `motor_id`, odometer unit, battery voltage scaling.

## Interface

- **The simulator** doesn't publish `/bunker_status` or `/bunker_rc_state`, and its bringup has no `rviz_config`
  yet.
- **`bunker:=true` in the bringup races the CAN setup**; start the base with `bunker_only` instead.
- **The `navigation` RViz view shows `/odometry/local`**, but in local mode the EKF publishes `/odometry/filtered`
  (only GPS mode remaps it to `/odometry/local`), so that display stays empty with `full_navigation`.
