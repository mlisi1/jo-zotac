# A field session

The full sequence for a GPS mission. For a local mission (no GPS) use `full_navigation` instead of
`full_gps_navigation` and skip the heading alignment.

!!! warning "Safety"
    Keep the RC transmitter in hand for the whole session. Nav2 has obstacle avoidance; the heading alignment
    drive does **not**. Turning the RC off while SWB is in CAN is **not detected** by the robot
    ([Known limits](../operations/limits.md)): switch SWB to RC before putting the transmitter down.

## Before leaving

- [ ] Batteries charged (`/bunker_status` `battery_voltage`).
- [ ] The mission file (`jo_navigation/missions/<name>.yaml`) has the waypoints you want.
- [ ] `git log -1` on the robot is the commit you expect; the image is built.
- [ ] Internet on the robot (mobile hotspot) if you need RTK.

## On site

Each step in its own container shell (`docker compose exec jo-zotac bash`).

1. **Base:** `bunker_only`. Turn the RC on, flick SWB to RC and back to CAN (safe mode).
2. **Stack:** `full_gps_navigation`. Wait until GLIM is running (its log lines in the GLIM group) and RViz shows
   the map growing.
3. **Health:** `diagnostics`. Everything green or explained before moving.
4. **GNSS:** check the fix quality (RTK fixed is GGA quality 4, float 5). Without RTK fixed, waypoints can be off
   by tens of centimetres.
5. **Recording:** `record_all <name>`. Start it **after** the NTRIP client has connected: it logs its password at
   connect, and a bag recorded from bringup start would contain it.
6. **Heading alignment:** `heading_align 5`. Enter starts a straight 5 m drive; check the result; Enter applies
   it. Needed **before every GPS mission**, because GLIM's map has an arbitrary heading. See
   [Localization](../stack/localization.md#heading-alignment).
7. **Mission:**
   ```bash
   ros2 run jo_navigation send_gps_waypoints.py --ros-args \
       -p mission_file:=/home/ros/src/jo_navigation/missions/<mission>.yaml -p mode:=auto   # or step
   ```
8. **Stop the recording** (Ctrl-C), then **save the map** if you want it: `save_map <name>` (works with GLIM
   running or after it stopped).
9. Stop the stack and the base (Ctrl-C).

## After

- Bags are in `bags/<YYYYmmdd_HHMMSS>_<name>`, maps in `saved_maps/`.
- Copy them off the robot (they are large; `record_all` keeps raw images).
- `extract_videos <bag>` writes one mp4 per camera stream.
