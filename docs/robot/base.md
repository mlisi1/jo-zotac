# Bunker Pro base

An AgileX Bunker Pro: two tracks, one motor driver per track, a base controller that talks CAN, and a radio
remote control (RC). The PC drives it through a USB-CAN adapter (`can0`, 500 kbit/s).

## Driver

`bunker_base` from the forks [`mlisi1/bunker_ros2`](https://github.com/mlisi1/bunker_ros2) and
[`mlisi1/ugv_sdk`](https://github.com/mlisi1/ugv_sdk) (branch `dev`, pinned in the Dockerfile). Upstream
AgileX code had several problems on the Bunker Pro; the forks fix them (both motor drivers reported, no stray
TF, odometry covariance, CAN timestamps, RC state, a clean shutdown).

Start it in its own terminal:

```bash
bunker_only                          # CAN up, bunker_base, CAN down when it stops
bunker_only bunker_safe_mode:=false  # without safe mode
```

## Topics

| Topic | Type | Rate | Content |
|---|---|---|---|
| `/cmd_vel` (in) | `geometry_msgs/Twist` | — | `linear.x`, `angular.z` to the base (gated by safe mode) |
| `/odom` | `nav_msgs/Odometry` | 50 Hz | track odometry, `odom → base_link`, **no TF** (the EKF owns that transform) |
| `/bunker_status` | `bunker_msgs/BunkerStatus` | 50 Hz | battery, errors, control mode, both motor drivers, per-track odometers, safe-mode state |
| `/bunker_rc_state` | `bunker_msgs/BunkerRCState` | 50 Hz | RC switches (SWA–SWD), sticks, knob VRA |

`/odom` integrates the base's own velocity estimate once per CAN frame. Its pose covariance grows with the
distance driven and the angle turned (tracks slip, most when turning); the velocity covariance is fixed. The
values are parameters (`odom_cov.*`). Nothing in the stack fuses `/odom` today.

`/bunker_status` details:

- `actuator_states[2]`: the two motor drivers (`motor_id` 1 and 2 on the Bunker Pro, CAN 0x252/0x253), each with
  rpm, current, encoder pulses, driver voltage and temperatures, fault flags.
- `left_odometer`, `right_odometer`: cumulative distance per track since the base powered on (the base reports
  mm; converted to m).
- Light fields: the controller sends a light frame, but **the Bunker Pro has no lights**; the values mean nothing.

!!! question "Not yet verified on the robot"
    Which `motor_id` is the left track (sign of `rpm` turning on the spot); whether the odometers are really in mm;
    the battery voltage scaling (the raw status bytes suggest the SDK's 0.1 V unit may be wrong for this base).

## Who drives: SWB

The RC's **SWB** switch selects who controls the base:

| SWB | Control mode | Who drives |
|---|---|---|
| up | CAN (1) | the PC (`/cmd_vel`) |
| middle | RC (3) | the RC sticks |

With the RC **off**, the base accepts CAN commands: upstream, the robot can drive on `/cmd_vel` with no
transmitter at all. That's what safe mode is for.

## Safe mode

On by default (`bunker_safe_mode:=true` in the bringup). `/cmd_vel` reaches the base only once the RC
transmitter has **proven to be on**:

1. Turn the RC on.
2. **Flick SWB to RC and back to CAN** once (moving a stick also works).
3. `/bunker_status` `command_gate` says "enabled: RC confirmed".

Why a flick: the base doesn't report the RC link on CAN. With the transmitter off it still sends an RC frame
(all switches up, sticks centred) and no error, exactly like a transmitter that's on and untouched. Only a
**change** in the RC reading proves a live transmitter.

When it blocks (one zero-velocity command is sent at the switch to blocked):

| `command_gate` | Cause | To clear it |
|---|---|---|
| `blocked: waiting for the RC, flick SWB ...` | no RC change seen yet | flick SWB |
| `blocked: the base reports RC signal lost (error 0x0004, latched ...)` | the RC dropped while SWB was in RC; the base latches the error | clear it on the base (power cycle, to be confirmed), then flick SWB |
| `blocked: no status/RC frames from the base` | CAN frames stopped for > 0.5 s | check the base, CAN, the adapter |

!!! danger "Limit"
    Turning the RC **off while SWB is in CAN is not detected**: the base sets no error in that case and keeps
    reporting the last RC values, so `/cmd_vel` stays enabled. Switch SWB to RC before putting the transmitter
    down. See [Known limits](../operations/limits.md).

## CAN

The bus carries ~400 frames/s from the base. The full map is in [Bunker CAN protocol](../reference/bunker-can.md).
`can0` is brought up by `jo_bringup/utils/can_up.sh` (and by the container's entrypoint at start).
