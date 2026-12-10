# AGENTS.md — jo-zotac

Instructions for AI agents working in this repository. The handbook (`docs/`, published with MkDocs) has the
details; its page for agents is `docs/agents.md`.

<!-- Skeleton: the other sections are filled in later. Only the rules below are in force for now. -->

## What this repository is

<!-- TODO -->

## Rules

### New algorithms are experiments

Any node or algorithm on trial (another SLAM, odometry, detector, planner, costmap layer, ...) is added as an
**experiment**, never straight into the Docker image, `jo_bringup` or `jo_navigation`. Handbook:
`docs/stack/experiments.md`.

1. **Create it with `python3 docker/utils/experiments/jo_exp.py new <name>`** and fill **every** field of
   `experiments/<name>/experiment.yaml`. Without a valid manifest the experiment is not built and not launched.
2. **`topics:` lists every topic the experiment publishes**, with its final name after remapping, debug and
   visualisation topics included. They are recorded by `record_all`, `record_compressed` and `record_sensors`.
   A topic that must not be recorded goes into `docker/utils/recording/not_recorded.yaml`, with a reason.
   When you add a publisher to an experiment, add its topic to the manifest in the same commit. Heavy topics
   (clouds, images, costmaps) also go into `best_effort:`.
3. **Pin the source** (`source.ref`: a commit or tag, never a branch), and use an https URL.
4. **Put Jo specifics in the adapter** `experiments/<name>/launch/jo.launch.py` (remaps, frames, parameters),
   not in the algorithm's repository.
5. **apt packages go into `apt:`**, never into a `rosdep install` or `apt-get` in a launch file or script. A
   missing one is added to the experiments apt layer of `docker/Dockerfile`, only with the maintainer's OK.
6. **Never publish `odom → base_link` or `map → odom`** from an experiment: run a SLAM or odometry in shadow mode.
7. **Check before committing:** `python3 docker/utils/experiments/jo_exp.py check <name>` must print OK. CI runs
   the same check.
8. **Promoting an experiment** into the core stack is the maintainer's decision.

## Building and testing

<!-- TODO -->

## Git

<!-- TODO -->
