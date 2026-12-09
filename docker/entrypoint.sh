#!/usr/bin/env bash
set -e

# 1) CAN for the Bunker base (absent when the adapter isn't plugged in, e.g. off the robot)
sudo ip link set can0 up type can bitrate 500000 2>/dev/null || echo "CAN interface not found"

# Bind-mounted output folders: Docker creates a missing host folder as root (e.g. saved_maps/ in a fresh
# clone), and then GLIM can't save maps nor the recorder write bags. Hand them to ros (top level only).
for d in /saved_maps /home/ros/bags /home/ros/calibration /home/ros/experiments; do
  if [ -d "$d" ] && [ ! -w "$d" ]; then
    sudo chown "$(id -u):$(id -g)" "$d" && echo "$d was not writable (root-owned?): now owned by $(id -un)"
  fi
done

# 2) Build the mounted packages (jo_bringup, jo_description, jo_navigation)
source /opt/ros/jazzy/setup.bash
colcon build \
  --packages-select jo_bringup jo_description jo_navigation \
  --symlink-install

# 3) Source the overlay. Aliases and helpers (save_map, record_*) come from utilities.sh via .bashrc:
#    shell functions wouldn't survive the exec below anyway
source install/setup.bash

# 3b) Experiments (experiments/ mounted, names in $JO_EXPERIMENTS): jo_exp.py (mounted, so it changes without a
#     rebuild) validates each manifest, clones the source if missing and builds it into the overlay
#     /home/ros/experiments/.ws. A broken experiment is reported and skipped: it never stops the container.
if [ -f /home/ros/utils/experiments/jo_exp.py ]; then
  python3 /home/ros/utils/experiments/jo_exp.py build || echo "[jo_exp] experiments build step failed"
  if [ -f /home/ros/experiments/.ws/install/setup.bash ]; then source /home/ros/experiments/.ws/install/setup.bash; fi
fi

# 4) Run whatever was passed (bash, ros2 launch ...)
exec "$@"
