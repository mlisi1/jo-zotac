# Bunker CAN protocol

AgileX protocol V2 as implemented by `ugv_sdk`, with what was measured on Jo's Bunker Pro (2026-11-27/30,
`can0`, 500 kbit/s). Multi-byte values are big-endian.

## Frames from the base

| ID | Rate on Jo | Content | Used for |
|---|---|---|---|
| `0x211` | 5 Hz | system state: byte 0 vehicle state, byte 1 control mode, bytes 2–3 battery voltage, bytes 4–5 error code | `/bunker_status` |
| `0x221` | 50 Hz | motion state: linear (mm/s) and angular (0.001 rad/s) velocity | `/odom`, `/bunker_status` |
| `0x231` | 2 Hz | light state (the Bunker Pro has no lights) | `/bunker_status` (meaningless) |
| `0x241` | 50 Hz | RC: byte 0 switches, bytes 1–4 sticks, byte 5 knob VRA, byte 6 reserved, byte 7 counter | `/bunker_rc_state`, safe mode |
| `0x252`, `0x253` | 50 Hz | motor drivers 1 and 2, high-speed: rpm, current, encoder pulses | `/bunker_status` |
| `0x262`, `0x263` | 10 Hz | motor drivers 1 and 2, low-speed: driver voltage, temperatures, fault flags | `/bunker_status` |
| `0x311` | 50 Hz | per-track odometers (left, right; int32, mm per the protocol, but the published value moves ~0.0024 per metre: unit unresolved) | `/bunker_status` |

The drivers report as `motor_id` 1 and 2 (`0x251 + id`, `0x261 + id`): **1 = right track, 2 = left** (checked
from the 2026-11-30 bags). Upstream code only read ids 0 and 1, so one driver was missing.

## Control mode (byte 1 of `0x211`)

| Value | Mode |
|---|---|
| 0 | standby |
| 1 | CAN (SWB up) |
| 2 | UART |
| 3 | RC (SWB middle) |

## Error code (bytes 4–5 of `0x211`)

| Bit | Meaning |
|---|---|
| 0x0001 | battery fault |
| 0x0002 | battery warning |
| 0x0004 | RC signal lost: set when the RC drops **while SWB is in RC**, latched (stays set after the RC returns); vehicle state goes to 2 |
| 0x0008–0x0040 | motor 1–4 communication |
| 0x0100 | motor driver |
| 0x0200 | high-level (CAN) communication |

## RC switches (byte 0 of `0x241`)

Two bits per switch: SWA bits 0–1, SWB bits 2–3, SWC bits 4–5, SWD bits 6–7. `10` = up, `01` = middle, `11` = down.

| Byte 0 | Seen when |
|---|---|
| `AA` | all switches up: RC on with SWB in CAN, **and also RC off** (the base keeps sending this) |
| `A6` | SWB middle (RC control) |

After an RC loss the frame **freezes** at its last values; byte 7 keeps counting at 50 Hz whether the RC is on or
off. Nothing in these frames tells an off transmitter from an idle one: hence safe mode's "flick to confirm".

## Commands to the base

`bunker_base` sends motion commands (linear, angular) and, at start, enables commanded mode. The safe-mode gate
decides whether `/cmd_vel` reaches the bus.

## Reading the bus

`can-utils` isn't in the image; a few lines of Python read it:

```bash
python3 - <<'EOF'
import socket, struct, time, collections
s = socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW); s.bind(("can0",))
c = collections.Counter(); t = time.time()
while time.time() - t < 3:
    c[struct.unpack("<I", s.recv(16)[:4])[0] & 0x1FFFFFFF] += 1
for i, n in sorted(c.items()): print(f"0x{i:03X} {n/3:6.1f} Hz")
EOF
```
