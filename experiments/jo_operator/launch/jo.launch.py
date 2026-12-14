# Jo adapter for jo_operator (gdl-res/jo_remote_control_app): the operator web app on port 8080.
# DRIVES by default (maintainer, 2026-12-14; AGENTS.md rule 10): goals to the core GPS Nav2, /cmd_vel and
# /speed_limit; core Nav2 stays launched (jo_operator is its client, not a replacement). jo_operator_drive:=false is a
# dry run: they go under /jo_operator/, where nothing listens, and the app refuses to arm.
# Only arguments prefixed jo_operator_ are read from the command line (rule 6):
#   jo_operator_drive:=false         dry run (default true: drive through the core Nav2; refused next to a driving
#                                    operator_follow)
#   jo_operator_params:=<file>       the app's parameter file (default: the package's config/operator.yaml)
#   jo_operator_host:=<ip>           interface to listen on (default 0.0.0.0, every interface)
#   jo_operator_port:=<port>         default 8080
#   jo_operator_camera_topic:=<t>    raw colour shown in the app ('' = none)
#   jo_operator_log_dir:=<dir>       the app's log (jo_operator.log: errors of the app and of the browsers, events,
#                                    SAFE_STOP reasons); default /home/ros/bags/jo_operator_logs (on the host: bags/)
import os
import re

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import LogInfo, OpaqueFunction
from launch_ros.actions import Node

PREFIX = 'jo_operator_'

# Jo's values for what the command line may override. Everything else Jo-specific is in _node(); safety thresholds,
# speeds and advance steps come from the params file (the app's own tuning).
JO = {
    'host': '0.0.0.0',
    'port': '8080',
    'camera_topic': '/back_camera/camera/color/image_raw',
    'log_dir': '/home/ros/bags/jo_operator_logs',
}
CORE = {  # drive: the core GPS Nav2 and base topics
    'navigate_to_pose_action': '/navigate_to_pose',
    'navigate_through_poses_action': '/navigate_through_poses',
    'cmd_vel_topic': '/cmd_vel',
    'speed_limit_topic': '/speed_limit',
}
DRY = {k: '/jo_operator/' + v.lstrip('/') for k, v in CORE.items()}  # dry run: nothing listens there


def _node(context, *args, **kwargs):
    cfg = context.launch_configurations
    on = lambda k, default='false': cfg.get(k, default).lower() in ('true', '1')
    drive = on(PREFIX + 'drive', 'true')
    # Drive interlock: one motion owner. A driving operator_follow publishes /cmd_vel itself (a steady zero at 20 Hz
    # while not following); its launch refuses a driving jo_operator, and this one refuses the reverse, so the pair
    # is caught whichever adapter is included first.
    others = set(re.split(r'[,\s]+', cfg.get('experiment', '')))
    if drive and 'operator_follow' in others and on('operator_follow_drive', 'true'):
        raise RuntimeError('jo_operator and operator_follow both drive /cmd_vel: two motion owners. Launch one, or '
                           'set jo_operator_drive:=false / operator_follow_drive:=false on the other.')
    a = {k: cfg.get(PREFIX + k, v) for k, v in JO.items()}
    params_file = cfg.get(PREFIX + 'params') or os.path.join(
        get_package_share_directory('jo_operator'), 'config', 'operator.yaml')
    overrides = {
        'host': a['host'],
        'port': int(a['port']),
        'camera_topic': a['camera_topic'],
        'log_dir': a['log_dir'],
        # kept in the container's /tmp: survives a respawn (the goal is cancelled), not a container restart
        'active_goal_file': '/tmp/jo_operator_active_goal.json',
        'mission_dir': '/home/ros/src/jo_navigation/missions',
        'odom_topic': '/odometry/global',
        'gnss_topic': '/gnss',
        'gps_odom_topic': '/odometry/gps',
        'heading_ready_topic': '/heading_alignment/ready',
        'bunker_status_topic': '/bunker_status',
        'fromll_service': '/fromLL',
        'map_frame': 'map',
        'status_topic': '/jo_operator/status',
        'drive_enabled': drive,
        'use_sim_time': on('use_sim_time'),
        **(CORE if drive else DRY),
    }
    actions = []
    if not (on('localization_gps') and on('navigation_gps')):
        actions.append(LogInfo(msg='[jo_operator] needs localization_gps:=true navigation_gps:=true: without them '
                                   'missions cannot be loaded (no /odometry/gps, /fromLL or GPS Nav2)'))
    actions.append(LogInfo(msg='[jo_operator] ' + (
        'DRIVE: goals to the core Nav2, /speed_limit, /cmd_vel' if drive else
        'DRY RUN (jo_operator_drive:=false): goals, /cmd_vel and /speed_limit under /jo_operator/')
        + f', http://{a["host"]}:{a["port"]}'))
    actions.append(Node(
        package='jo_operator',
        executable='operator_server',
        name='jo_operator',
        output='screen',
        emulate_tty=True,
        respawn=True,
        respawn_delay=2.0,
        parameters=[params_file, overrides],
    ))
    return actions


def generate_launch_description():
    return LaunchDescription([OpaqueFunction(function=_node)])
