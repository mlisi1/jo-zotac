# For agents

This page is for AI agents (and humans new to the project) about to **change** Jo's software.
Machine-readable versions of the whole handbook are at [`llms.txt`](https://mlisi1.github.io/jo-zotac/llms.txt)
and [`llms-full.txt`](https://mlisi1.github.io/jo-zotac/llms-full.txt).

## Where you are

- This repository (`jo-zotac`) is edited on a **development laptop**, but the `jo-zotac` image is built and
  run only on the **robot PC**. The laptop has no sensors, no CAN bus, no `.env` and usually no robot image:
  hardware tests can't run there. Driver code can be built and unit-tested on the laptop (see
  [Testing without the robot](#testing-without-the-robot)).
- The maintainer runs commands on the robot and pastes the output back. Robot-side changes come back as an
  archive (diffs, untracked files) and are committed on the laptop.
- The robot is often on **mobile data** (limited): prefer the cached, small rebuilds (bumping a pinned ref
  only rebuilds the tail of the image, see [Docker image](stack/docker.md)).

## Rules

1. **Never change `jo_description` joints or origins.** They are the real robot's frames, from CAD and
   measurements. Sim-only content goes into `<gazebo>` tags (jo_sim's side).
2. **Don't change the robot's GLIM config** (`glim_config_bunker`) without the maintainer. Experiments go into
   `glim_config_bunker_sim` (jo_sim) first.
3. **Navigation and EKF tuning** (`localization*.yaml`, Nav2) only when the maintainer asks.
4. **Apt package changes** (versions, additions, removals) need the maintainer's OK.
5. **Every new node or topic** goes into the recording profiles
   (`docker/utils/recording/record_all|record_compressed|record_sensors.yaml`, with the `# Topics: N` header
   updated) **and** into the DendROS config (`jo_bringup/config/dendROS.yaml`: its group; highlights only for
   INFO/stdout lines), in the same commit.
6. **Interface changes ripple to jo_sim.** jo_sim must expose the same topics, types, frames, TF ownership and
   rates. If you change one here, note the follow-up for jo_sim.
7. **Never commit credentials** (`.env`, NTRIP). The NTRIP client also logs its password at connect (a known,
   deferred bug): a bag recorded from bringup start would contain it.
8. **New algorithms are experiments.** A node on trial (another SLAM, odometry, detector, ...) goes in
   `experiments/<name>/` with a manifest, never straight into the image or jo_bringup. The manifest lists
   **every** topic the experiment publishes: they are recorded by `record_all`, `record_compressed` and
   `record_sensors`. No manifest, no build, no launch. See [Experiments](stack/experiments.md); the full rule
   list is in `AGENTS.md` at the repository root. In short:
    - **Motion:** an experiment meant to drive publishes on `/cmd_vel` (or sends goals to the core Nav2) by
      default, `<name>_drive:=false` for a dry run; its adapter refuses to launch next to another `/cmd_vel`
      publisher (core Nav2, another driving experiment). One that only evaluates commands keeps them on its
      own topic.
    - **TF:** no `odom → base_link` or `map → odom` (shadow mode); owning a core transform is the maintainer's
      decision (an adapter argument, off by default, and the core publisher not launched alongside).
    - **Its own namespace** when it runs next to the core stack (no second `/local_costmap`, `planner_server`,
      ...); a core component it replaces is not launched.
    - **Best-effort, uncompressed subscriptions** to heavy sensor topics (never make the camera driver encode
      for it); sensor mounts from TF, Jo-specific values in the adapter.
9. **`pid: host`:** the container shares the host's process table. `pkill -f` inside the container also hits
   host processes. Kill by PID or process group.

## Git

- Work on `dev`. `main` is the release branch.
- Commits: few, grouped by topic, **no `Co-Authored-By` line**.
- **Submodules and forks first, then this repo** with the pointer or ref bump; push in the same order. The HTTPS
  remotes have no credentials: push with `git push git@github.com:mlisi1/<repo>.git <branch>`.
- **Never push without the maintainer's approval.** When the maintainer asks for robot commands that need
  unpushed commits, push first; never hand out `git pull` steps for commits that aren't pushed.
- The repository ignores `*.md` except this handbook (`docs/`) and `README.md`. Local notes (`CLAUDE.md`,
  `CALIBRATION.md`, ...) stay untracked on purpose.

## Before you change anything

- Read [Design decisions](decisions.md): most "odd" settings have a measured reason (the IMU's device-side
  rotation, best-effort QoS for RViz and visual odometry, RVL depth compression, the LiDAR watchdog idling at
  300 rpm, the Bunker safe mode's limits, ...).
- Read [Known limits](operations/limits.md): what is known not to work and was accepted.
- Check the local `CLAUDE.md` (if present on your machine): it holds the current state and the next steps.

## Where things live

| You want to change | Look in |
|---|---|
| what the bringup launches, its arguments | `jo_bringup/launch/jo_bringup.launch.py` |
| sensor driver parameters | `jo_bringup/config/{imu,cameras}/` (Velodyne: the driver package's defaults) |
| aliases and helpers | `docker/utils/utilities.sh`, `recordings.bash`, `save_map.bash` |
| recorded topics | `docker/utils/recording/*.yaml` |
| GLIM, EKFs, navsat, Nav2, missions | `jo_navigation/` (submodule) |
| frames | `jo_description/urdf/` (submodule, **read-only** without the maintainer) |
| what's in the image | `docker/Dockerfile` (needs a rebuild); everything else is mounted |
| host settings (udev, CPU idle, LiDAR watchdog) | `host/` (installed with `sudo bash host/install_host_rules.sh`) |
| the Bunker driver | the forks `mlisi1/ugv_sdk` and `mlisi1/bunker_ros2` (branch `dev`, pinned in the Dockerfile) |
| log colours and groups | `jo_bringup/config/dendROS.yaml` |
| topic-health thresholds | `jo_bringup/config/testudo.yaml` |
| an algorithm on trial | `experiments/<name>/` (manifest + adapter), [Experiments](stack/experiments.md) |

## Testing without the robot

| Change | Verify with |
|---|---|
| a launch file or config | build the three mounted packages in a `jo-zotac` image and `ros2 launch ... --show-args`, or run it without hardware: drivers time out, the rest starts |
| driver code (ugv_sdk, bunker_ros2) | build in a ROS 2 Jazzy container (`libasio-dev` needed) and feed recorded CAN frames through the SDK parser |
| localization or navigation | replay a field bag (mounted **read-only**) with `use_sim_time:=true`, `--clock`, `ROS_DOMAIN_ID` != 0 |
| host scripts | run them against a fake endpoint (e.g. a fake VLP-16 web server) and a dummy process |
| the docs | `pip install -r docs/requirements.txt && mkdocs build --strict` |

Never use the maintainer's ROS domain (0) for tests. Mount bags read-only. Stop what you start.
