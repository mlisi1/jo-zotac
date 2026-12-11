# Includes the experiments named in `experiment:=a,b` (jo_bringup passes it through). Installed by jo_exp.py
# into the GENERATED package jo_experiments, next to config/status.yaml (what was built at container start).
#
# Refuses to start (whole launch aborts) an experiment that is unknown, not in $JO_EXPERIMENTS, has an invalid
# manifest or failed to build: asking for an experiment and silently not getting it is worse than not starting.
# Each experiment's include is scoped (its launch arguments don't reach the others).
# Also starts `jo_exp audit`: from 30 s after start, every 60 s, it warns about published topics that no
# recording profile or manifest covers. Handbook: docs/stack/experiments.md
import os
import re

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess, GroupAction, IncludeLaunchDescription, LogInfo, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def _include(context, *args, **kwargs):
    names = [n for n in re.split(r'[,\s]+', LaunchConfiguration('experiment').perform(context)) if n]
    if not names:
        return []
    cfg = os.path.join(get_package_share_directory('jo_experiments'), 'config')
    with open(os.path.join(cfg, 'status.yaml')) as f:
        status = yaml.safe_load(f) or {}
    with open(os.path.join(cfg, 'meta.yaml')) as f:
        meta = yaml.safe_load(f)
    actions = []
    for n in names:
        st = status.get(n)
        if st is None:
            raise RuntimeError(
                f"experiment '{n}' was not built in this container: add it to JO_EXPERIMENTS (.env) and restart "
                f"the container. Built now: {sorted(k for k, v in status.items() if v['state'] == 'built')}")
        if st['state'] != 'built':
            raise RuntimeError(f"experiment '{n}' is {st['state']}: {st['error']} (`jo_exp list`, `jo_exp check {n}`)")
        with open(os.path.join(st['dir'], 'experiment.yaml')) as f:
            m = yaml.safe_load(f)
        src = f"{st['head'][:8]}{' +local changes' if st['dirty'] else ''}"
        actions += [
            LogInfo(msg=f"[jo_exp] experiment {n} ({src}): {m['launch']}"),
            # Scoped: an experiment sees the bringup's launch configurations, but what its adapter sets (the
            # launch_arguments of its includes: odom_topic, lidar_topic, ...) stays inside it. Unscoped, the
            # values leaked into the experiments included after it (tested 2026-12-11).
            GroupAction(scoped=True, actions=[
                IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(st['dir'], m['launch'])))]),
        ]
    actions.append(ExecuteProcess(
        cmd=['python3', meta['tool'], 'audit', '--watch', '30'],
        name='jo_exp_audit', output='screen', sigterm_timeout='2'))
    return actions


def generate_launch_description():
    return LaunchDescription([OpaqueFunction(function=_include)])
