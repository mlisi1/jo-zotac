# Experiments

An **experiment** is an algorithm on trial on Jo: another SLAM, an odometry, a perception or planning node
(operator following, road-edge costmaps, ...). Experiments plug into the stack **without rebuilding the image**
and **without editing the core configuration**. Every experiment declares what it is in a **manifest**, and the
stack uses that manifest to clone, build, launch, colour and record it.

!!! danger "No manifest, no experiment"
    The manifest (`experiments/<name>/experiment.yaml`) is the only way in. Without a valid manifest an experiment
    is **not cloned, not built and not launched**. This is enforced in four places:

    1. the container entrypoint refuses to build it,
    2. `experiment:=<name>` refuses to launch it (the whole launch aborts),
    3. CI (`.github/workflows/experiments.yml`) rejects an invalid manifest on push and in pull requests,
    4. `jo_exp audit` warns about every published topic that no recording profile or manifest covers, so a
       forgotten topic shows up in the launch output and at every `record_*`.

## Quick start

```bash
# on the laptop, in the repository
python3 docker/utils/experiments/jo_exp.py new my_algo     # experiments/my_algo/ from the template
#   fill experiments/my_algo/experiment.yaml (every TODO) and launch/jo.launch.py
python3 docker/utils/experiments/jo_exp.py sync my_algo    # clone the source at the pinned ref
python3 docker/utils/experiments/jo_exp.py check my_algo   # must say OK
git add experiments/my_algo && git commit                  # the manifest and the adapter are tracked
```

```bash
# on the robot (after pulling)
JO_EXPERIMENTS=my_algo docker compose up -d   # or JO_EXPERIMENTS=my_algo in .env
docker compose exec jo-zotac bash
jo_exp list                                   # my_algo: built
full_navigation experiment:=my_algo           # the stack + the experiment
record_compressed test_my_algo                # its topics are recorded too
```

## How it works

```mermaid
flowchart LR
  M["experiments/NAME/experiment.yaml<br/>(tracked)"] -->|"entrypoint: jo_exp build"| S["src/ cloned at the pinned ref"]
  M -->|"apt: (docker compose build)"| I["image: experiments' apt layer"]
  I --> O
  S --> O["overlay experiments/.ws<br/>(on top of the image's workspace)"]
  M --> J["generated package jo_experiments<br/>DendROS groups, build status"]
  O --> L["experiment:=NAME<br/>includes launch/jo.launch.py"]
  J --> L
  M -->|"topics"| R["record_all / compressed / sensors"]
  L --> A["jo_exp audit<br/>published but not recorded?"]
```

- **Image build.** `docker compose build` installs the `apt:` packages of every manifest in `experiments/`, in
  a layer near the end of the image (see [apt packages](#apt-packages)).
- **Container start.** `docker/entrypoint.sh` runs `jo_exp build` for every name in `$JO_EXPERIMENTS`. For each
  one it validates the manifest, clones `source.repo` into `experiments/<name>/src/` (only if it isn't there yet),
  checks the packages against the manifest, and builds them with colcon into the overlay `experiments/.ws/`,
  which sits on top of the image's workspace. Then it generates the package `jo_experiments`, which holds the
  DendROS groups and the build status.
- **A broken experiment never stops the robot.** If an experiment is invalid or fails to build, the entrypoint
  reports it in red, marks it `invalid` or `failed`, and goes on. Asking for it with `experiment:=` then aborts
  that launch with the reason.
- **Builds are incremental.** `experiments/.ws/` lives on the host (it's gitignored), so a restart rebuilds only
  what changed.
- **Launch.** `experiment:=a,b` on the bringup (or any alias) includes each experiment's **adapter**
  `experiments/<name>/launch/jo.launch.py`. Every bringup argument is visible inside it (`use_sim_time`,
  `front_cam`, ...). Each adapter is included in its own scope: the launch arguments it sets stay inside it and
  never reach another experiment. It also starts `jo_exp audit`.
- **Logs.** Each experiment gets its own DendROS group, built from the `dendros:` section of its manifest.
  jo_bringup names `jo_experiments` literally, which is how DendROS finds and merges that config.
- **Recording.** `record_all`, `record_compressed` and `record_sensors` record their profile **plus every topic
  of every built experiment**. They also write `<bag>.experiments.yaml` next to the bag (which commit of each
  experiment was built, and whether it had local changes) and run the audit once.

## The manifest

```yaml
name: person_detector                 # = the folder name (an illustration, not a real experiment)
description: LiDAR person detector, compared against the camera detections
owner: who to ask about it
source:
  repo: https://github.com/someone/person_detector.git   # https: the robot has no git credentials
  ref: 1a2b3c4                        # a commit or tag; a branch name is rejected
packages: [person_detector_msgs, person_detector]
launch: launch/jo.launch.py           # the Jo adapter, relative to the experiment folder
nodes: [person_detector_node]         # executable and node names (DendROS)
topics:                               # EVERY topic it publishes, absolute, after remapping
  - /person_detector/detections
  - /person_detector/markers
best_effort:                          # optional: heavy topics, recorded best effort (each also in topics)
  - /person_detector/markers
apt:                                  # optional: apt packages it needs, installed by the image build
  - ros-jazzy-vision-msgs
depends: [tracker_msgs]               # optional: experiments built first; required (not built without them)
after: [road_edges]                   # optional: built first if they are active too; used when present
dendros:
  label: PDET
  color: "#E07AFF"
  # highlight: [...]                  # optional, same format as jo_bringup/config/dendROS.yaml
```

`jo_exp check` rejects a manifest when:

- any field is missing or still holds a template `TODO`;
- `name` is not the folder name;
- `source.ref` is a branch name;
- a topic name is not absolute, or is listed twice;
- a `best_effort` topic is not in `topics`, or an `apt` entry is not a Debian package name;
- a `depends`/`after` entry is not an experiment in `experiments/`;
- the adapter launch file is missing;
- the DendROS colour or label is a core-stack one, or another experiment's;
- the cloned source holds a package that isn't listed (list it, or put a `COLCON_IGNORE` in its folder), or a
  listed package is missing from the source.

### Topics: what has to be listed

**Every topic the experiment publishes**, with its final name after remapping. Its inputs (`/velodyne_points`,
`/imu/data`, ...) are already recorded by the core profiles, so they don't belong here.

- The topics are added to **all three** profiles (`record_all`, `record_compressed`, `record_sensors`) while the
  experiment is built. Nothing is lost if a bag is started with the "wrong" profile.
- Debug and visualisation topics count too: if a topic is published, list it. A topic you really don't want in
  the bags goes into `docker/utils/recording/not_recorded.yaml`, with a reason.
- Heavy topics (images, dense clouds, costmaps) also go into `best_effort:`. At record time they are added to
  the best-effort QoS overrides (`docker/utils/recording/qos_overrides.yaml`), so a slow recorder drops bag
  messages instead of throttling the publisher.

### Experiments that build on each other

An experiment can use another one's packages (its messages, a library). Each experiment is built on top of the
ones built before it, so the order matters, and `jo_exp build` takes it from the manifests rather than from the
order of `$JO_EXPERIMENTS`:

- `depends: [other]`: **required**. `other` is built first; if it isn't in `$JO_EXPERIMENTS` or fails, this
  experiment is not built (`failed`, with the reason).
- `after: [other]`: **optional**. If `other` is active it is built first, so an optional `find_package` finds
  it; if not, this experiment builds without it.
- A dependency cycle fails every experiment in it.

### apt packages

List the apt packages an experiment needs in `apt:`. You don't have to find them by hand: at container start,
`jo_exp build` runs `rosdep check` on the source, and if a `package.xml` needs a system package the image lacks,
the experiment is marked `failed` with the package names to add.

- **They are installed when the image is built** (`docker compose build`), never at container start: no
  downloads on the robot's mobile data at every start. The image build installs the `apt:` packages of **every**
  manifest in `experiments/`, so switching `$JO_EXPERIMENTS` needs no rebuild.
- **Only the tail rebuilds.** The packages go into one of the last layers of `docker/Dockerfile`. Its cache
  depends only on the `apt:` lists (a build stage extracts them; `.dockerignore` sends only the manifests to the
  build), so editing a manifest's topics downloads nothing.
- **The core stack is protected.** Each experiment's packages are installed only if a dry run shows that they
  install cleanly and upgrade or remove nothing already in the image (GLIM, Nav2 & co. keep their versions).
  Otherwise they are skipped, the image still builds, and at container start the experiment is marked `failed`
  with the reason (the build's report is `/opt/jo_experiments_apt.yaml`).
- **Reviewing the `apt:` lines is the approval.** The commit that adds or changes an experiment shows them.
- A `package.xml` dependency that rosdep reports wrongly (an optional one, or one built some other way) goes
  into `rosdep_skip:` (rosdep keys). Keys rosdep can't resolve at all (packages built from source in the image,
  other experiments) only print a warning.

| At container start | Means | Do |
|---|---|---|
| `the package.xml files need system packages the image lacks: X` | `X` missing from `apt:` | add it to `apt:`, `docker compose build` |
| `The image was built before the manifest listed them` | the image is older than the manifest | `docker compose build` |
| `The image build skipped them: ...` | not installable, or would change the core stack | fix `apt:`; a conflict needs a sidecar (below) |

### The adapter (`launch/jo.launch.py`)

Keep the algorithm's own repository generic. Everything specific to Jo goes in the adapter: remaps to Jo's
topics, frame ids (see [Topics and frames](../reference/topics-frames.md)), parameters, and `use_sim_time`.
The template shows the pattern.

A launch argument given on the bringup's command line (`costmap:=true`) reaches **every** included launch that
declares it, inside every experiment. So the adapter passes **every** argument of the algorithm's launch
explicitly (its Jo value or its default), and the ones it lets the command line override get names that are
clearly its own (`curb_costmap:=`, mapped to `costmap`), or two experiments running together will both react.

!!! warning "TF ownership"
    The EKF owns `odom → base_link`. GLIM (local mode) or the map EKF (GPS mode) owns `map → odom`. An
    experimental SLAM or odometry must **not** publish these transforms: run it in shadow mode (its own frame
    names, TF publishing off) and compare its output topics. Swapping the odometry source of the EKF is a core
    change for the maintainer.

## Commands

All of them run inside the container (`jo_exp` is a shell function). `new` and `check` also run on the laptop
with `python3 docker/utils/experiments/jo_exp.py`.

| Command | Does |
|---|---|
| `jo_exp new <name>` | scaffold `experiments/<name>/` from `experiments/_template/` |
| `jo_exp check [<name>...]` | validate the manifests (and the cloned source, if present) |
| `jo_exp sync [<name>...]` | clone, or check out the pinned ref; leaves a source with local changes alone |
| `jo_exp build` | what the entrypoint runs; `JO_EXPERIMENTS=a,b jo_exp build` builds another set without a restart |
| `jo_exp list` | every experiment, its state (`built`, `failed`, `invalid`, `not built`) and the error |
| `jo_exp audit` | published topics that no profile, manifest or `not_recorded.yaml` covers: one warning per check, grouped by publisher |

## Developing on the robot

`experiments/<name>/src/` is an ordinary git clone, so you can edit it in place and then run `jo_exp build`.
Builds and bags still work, but:

- `jo_exp build` warns when the source is not at the pinned ref or has uncommitted changes;
- `<bag>.experiments.yaml` records the commit and the "local changes" flag, so you can tell which code produced
  a bag;
- before relying on the results, commit and push in the experiment's repository, then bump `source.ref` in the
  manifest.

## Testing without the robot

On the laptop, replay a field bag (mounted read-only) with `use_sim_time:=true` and `--clock`. Pass the same
`experiment:=` in a `jo-zotac` image (or in jo_sim, which mounts the same interface). The audit and the recording
merge work the same way on bags.

## Promoting an experiment

When an experiment becomes part of the stack, it leaves `experiments/`:

- its source goes into the image (`docker/Dockerfile`, pinned) or a submodule;
- its apt packages move from its manifest to the main apt layer of `docker/Dockerfile`;
- its launch goes into jo_bringup or jo_navigation;
- its topics go into the recording profiles (with the `# Topics: N` header updated);
- its DendROS group goes into `jo_bringup/config/dendROS.yaml`.

That is the maintainer's decision.

## Not covered yet

- **Experiments that need other dependencies** (other GTSAM, CUDA or PCL versions, ML runtimes). Plain apt
  packages are covered (`apt:` above); anything that conflicts with the image is not. These will run as sidecar containers (`FROM jo-zotac`, a Compose profile per experiment), designed with the first
  such candidate.
- **Swappable odometry slots** (feeding the EKF from an experiment instead of GLIM), designed with the first
  odometry candidate.
