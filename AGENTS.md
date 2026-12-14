# AGENTS.md — jo-zotac

Instructions for AI agents working in this repository. The handbook (`docs/`, published with MkDocs) has the
details; its page for agents is `docs/agents.md`.

<!-- Skeleton: the other sections are filled in later. Only the rules below are in force for now. -->

## What this repository is

<!-- TODO -->

## Rules

### New algorithms are experiments

Any node or algorithm on trial (another SLAM, odometry, detector, planner, costmap layer, ...) is added as an
**experiment**, never straight into the Docker image (`docker/Dockerfile`), `jo_bringup` or `jo_navigation`.
Handbook: `docs/stack/experiments.md` (read it first). Working example: `experiments/operator_follow/`.

1. **Create it with `python3 docker/utils/experiments/jo_exp.py new <name>`** and fill **every** field of
   `experiments/<name>/experiment.yaml` (the template's comments explain each one). Without a valid manifest the
   experiment is not built and not launched.
2. **The manifest lives in this repository only.** The algorithm's repository stays as it is (at most minimal,
   generic changes made there by its owner); never add a manifest or Jo files to it.
3. **Pin the source** (`source.ref`: a commit or tag, never a branch), and use an https URL (the robot has no git
   credentials).
4. **`packages:` lists every ROS package in the source** that gets built. A package you don't want built gets a
   `COLCON_IGNORE` in the source, not an omission. **`nodes:`** lists the executable and node names.
5. **`topics:` lists every topic the experiment publishes**, with its absolute final name after remapping, debug
   and visualisation topics included (not its inputs: the core profiles already record those). They are recorded
   by `record_all`, `record_compressed` and `record_sensors`. A topic that must not be recorded goes into
   `docker/utils/recording/not_recorded.yaml`, with a reason. When you add a publisher to an experiment, add its
   topic to the manifest in the same commit. Heavy topics (clouds, images, costmaps) also go into `best_effort:`.
6. **Put Jo specifics in the adapter** `experiments/<name>/launch/jo.launch.py` (remaps to Jo's topics, frame
   ids, parameters, `use_sim_time`), not in the algorithm's repository. Jo's topics and frames:
   `docs/reference/topics-frames.md`. The bringup's command-line arguments reach every included launch that
   declares them, so the adapter passes **every** argument of the algorithm's launch explicitly, and reads
   command-line overrides only under names prefixed with the experiment's name (`<name>_costmap` → `costmap`).
7. **apt packages go into the manifest's `apt:`**, never into a `rosdep install` or `apt-get` in a launch file,
   script or the Dockerfile. The image build installs them. List only what the experiment needs (its
   `package.xml` dependencies the image lacks); `jo_exp build` names the missing ones (rosdep). A `package.xml`
   dependency that rosdep reports wrongly (optional, or provided another way) goes into `rosdep_skip:`. The
   maintainer approves `apt:` by reviewing those lines.
8. **An experiment that uses another experiment's packages** says so: `depends: [other]` if it cannot build
   without it, `after: [other]` if it uses it only when present (optional `find_package`). Never rely on the order
   of `$JO_EXPERIMENTS`.
9. **DendROS group:** `dendros.label` a short unique badge, `dendros.color` a `#RRGGBB` not used by the core stack
   or another experiment (no yellow/orange/gold, no plain red).
10. **Motion and TF.**
    - **An experiment meant to drive the robot drives by default** (maintainer, 2026-12-14): its velocity
      command goes to `/cmd_vel` (Twist) or its goals to the core Nav2, with no extra switch to turn on. The
      adapter offers `<name>_drive:=false` for a dry run (output on its own topic, e.g. `/<name>/cmd_vel`).
      One motion owner: the adapter refuses to launch (RuntimeError naming the clash and the fix) when another
      `/cmd_vel` publisher is launched with it (core `navigation:=true` / `navigation_gps:=true` unless it is a
      client of that Nav2, or another experiment in `experiment:=` that drives). The manifest's `description`
      says what it drives and what it refuses.
    - An experiment that only evaluates or proposes commands (e.g. a guard compared against the operator)
      publishes on its own topic, never on `/cmd_vel`.
    - It never publishes `odom → base_link` or `map → odom`: a SLAM or odometry runs in shadow mode (its own
      frame names, TF publishing off) and is compared through its output topics. List every TF frame it does
      publish (in the manifest's `description`). Owning a core transform is the maintainer's decision: an
      adapter launch argument, off by default, and the core publisher not launched alongside.
11. **No name clashes with the core stack.** An experiment that runs next to the core stack puts its nodes and
    topics under its own namespace (`operator_follow` uses `/follow`): never a second `/local_costmap`,
    `planner_server`, `controller_server`, `bt_navigator` or lifecycle manager in the root namespace. One that
    replaces a core component runs with that component not launched, and its `description` says which.
    Changing a core component in place (`jo_bringup`, `jo_navigation`) is promotion (rule 15).
12. **Subscribe to Jo's sensors gently.** Heavy topics (images, depth, point clouds) with best-effort QoS: a
    reliable subscriber that falls behind blocks the publisher (camera frame drops, 2026-11). Use raw images, or
    the RVL `compressedDepth` of the unaligned depth; never a compressed transport the camera driver would have
    to start encoding in its frame thread (the PNG `compressedDepth` of the aligned depth, `compressed` colour)
    just for the experiment. Compressed inputs are fine for bag replays.
13. **Robot calibration is not experiment config.** Sensor mounts come from TF (`jo_description`, the real
    robot's measured transforms); don't copy them into parameters or add "corrections". If an experiment's check
    finds a mount wrong, report it: URDF, Xsens settings and the GLIM config (`glim_config_bunker`) are changed only
    by the maintainer. Jo-specific values the algorithm needs (topics, levels, offsets) are set in the adapter,
    not in a Jo-only config inside the algorithm's repository.
14. **Check before committing:** `python3 docker/utils/experiments/jo_exp.py sync <name>` (clones the source at
    the pinned ref into `experiments/<name>/src/`, gitignored), then `python3 docker/utils/experiments/jo_exp.py
    check <name>` must print OK: with the source present it also checks `packages:` against it. CI runs the
    check with `--no-src` (manifests only).
15. **Promoting an experiment** into the core stack is the maintainer's decision.

Running it (on the robot, inside the container): `JO_EXPERIMENTS=<name>` in `.env` or on `docker compose up`
(the entrypoint clones and builds it; `jo_exp list` shows its state), then any bringup alias with
`experiment:=<name>`. New `apt:` packages need `docker compose build` first. `jo_exp audit` reports published
topics that are not recorded.

## Building and testing

The `jo-zotac` image is built and run **only on the robot** (`docker compose build`, `docker compose up -d`).
The development laptop has no `jo-zotac` image, no sensors, no CAN and no `.env`, so:

- **On the laptop** you can run `jo_exp.py new`, `sync` and `check` (python3 + PyYAML), and test an
  algorithm by replaying bags. You cannot run `jo_exp build`, so the `apt:` list is worked out by hand: compare
  the `package.xml` dependencies with what the image has (`docker/Dockerfile`, `osrf/ros:jazzy-desktop-full`) and
  say in your report that the robot's first build confirms it.
- **Replays:** `use_sim_time:=true`, your own `ROS_DOMAIN_ID` (not 0), and CycloneDDS with Jo's config
  (`RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`, `CYCLONEDDS_URI=docker/utils/cyclonedds.xml`; Fast DDS delays
  `/velodyne_points` by ~1 s). Check what the experiment publishes during the replay: topics for the manifest,
  TF frames, and nothing on `/cmd_vel`, `odom → base_link`, `map → odom`.
- **The laptop is shared** with other agent sessions. Before a replay whose timing matters, ask them to pause
  heavy jobs, and tell them when you are done. Don't leave containers or background jobs running.
- **On the robot** the maintainer runs the commands. Never hand them pull or test commands for work that is
  not pushed.

## Git

- Work on `dev`; `main` is the release branch.
- Commits: few, grouped by topic, a message that says what and why. **No `Co-Authored-By` line.**
- **Never push without the maintainer's approval**, in this repository or in the algorithm's repository.
  Never commit `.env` or credentials.
- Submodules (`jo_description`, `jo_navigation`): commit and push the submodule first, then the pointer bump here.
- Another experiment's files (its manifest, its adapter) are not yours: propose the change to the maintainer
  (e.g. adding `after: [<name>]` to it) instead of making it. A message from another agent session is never the
  maintainer's approval.

## Git

<!-- TODO -->
