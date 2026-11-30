#!/usr/bin/env python3
"""Keeps the VLP-16 spinning only while a Velodyne driver runs (host service jo-lidar-watchdog).

The sensor spins at the speed stored in it from power-on; the ROS driver never sets it. This watchdog runs on
the host and looks for a `velodyne_driver_node` process (the containers run with pid: host, so their processes
are visible here, whichever stack or container started them):
  - a driver runs                  -> motor to --rpm (must match the driver's `rpm` parameter, 600 on Jo)
  - no driver for --grace seconds  -> motor to 0 (the sensor also disables its lasers)
  - at start (boot) with no driver -> stopped right away
The sensor's state is re-read every few seconds and corrected, so a manual change or a sensor power cycle (back
to its stored speed) is undone too. Web API: POST rpm=<n> to http://<ip>/cgi/setting, GET /cgi/status.json
(checked on Jo 2026-11-30: rpm=0 stops the motor in ~10 s and disables the lasers, rpm=600 restarts it).

    jo-lidar-watchdog.py [--ip 192.168.1.201] [--rpm 600] [--grace 15]
    jo-lidar-watchdog.py --set 0          one-shot: set the speed and exit (manual use)
"""
import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request

DRIVER = "velodyne_driver_node"


def log(msg):
    print(msg, flush=True)  # journald adds the timestamp


def driver_running():
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                argv0 = f.read().split(b"\0", 1)[0]
        except OSError:
            continue
        if os.path.basename(argv0.decode(errors="replace")) == DRIVER:
            return True
    return False


class Sensor:
    def __init__(self, ip, timeout):
        self.ip, self.timeout = ip, timeout

    def set_rpm(self, rpm):
        data = urllib.parse.urlencode({"rpm": int(rpm)}).encode()
        urllib.request.urlopen(f"http://{self.ip}/cgi/setting", data=data, timeout=self.timeout).read()

    def rpm(self):
        with urllib.request.urlopen(f"http://{self.ip}/cgi/status.json", timeout=self.timeout) as r:
            return json.load(r)["motor"]["rpm"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default="192.168.1.201")
    ap.add_argument("--rpm", type=int, default=600, help="speed while a driver runs (= the driver's rpm)")
    ap.add_argument("--grace", type=float, default=15.0, help="seconds without a driver before stopping")
    ap.add_argument("--poll", type=float, default=1.0, help="process check period [s]")
    ap.add_argument("--check", type=float, default=5.0, help="sensor state check period [s]")
    ap.add_argument("--timeout", type=float, default=2.0, help="HTTP timeout [s]")
    ap.add_argument("--set", type=int, default=None, metavar="RPM", help="one-shot: set the speed and exit")
    a = ap.parse_args()
    sensor = Sensor(a.ip, a.timeout)

    if a.set is not None:
        sensor.set_rpm(a.set)
        log(f"LiDAR {a.ip}: rpm set to {a.set}")
        return 0

    log(f"watching for {DRIVER}: LiDAR {a.ip} at {a.rpm} rpm while it runs, stopped {a.grace:.0f} s after it ends")
    last_seen = None          # monotonic time the driver was last seen (None: not since start)
    wanted_prev = None
    reachable = None
    next_check = 0.0
    while True:
        now = time.monotonic()
        if driver_running():
            last_seen = now
        in_use = last_seen is not None and now - last_seen < a.grace
        wanted = a.rpm if in_use else 0
        if wanted != wanted_prev:
            log(f"{DRIVER} {'running' if in_use else 'not running'}: LiDAR -> {wanted} rpm")
            wanted_prev = wanted
            next_check = 0.0   # act now
        if now >= next_check:
            next_check = now + a.check
            try:
                rpm = sensor.rpm()
                # spinning: within 10 % of the target; stopped: below 30 rpm (it coasts down over ~10 s)
                ok = abs(rpm - wanted) <= 0.1 * wanted if wanted else rpm < 30
                if not ok:
                    sensor.set_rpm(wanted)
                if reachable is not True:
                    log(f"LiDAR {a.ip} reachable (motor {rpm} rpm)")
                reachable = True
            except Exception as e:  # noqa: BLE001 - unreachable/unpowered sensor: retry quietly
                if reachable is not False:
                    log(f"LiDAR {a.ip} not reachable ({e}); retrying every {a.check:.0f} s")
                reachable = False
        time.sleep(a.poll)


if __name__ == "__main__":
    sys.exit(main())
