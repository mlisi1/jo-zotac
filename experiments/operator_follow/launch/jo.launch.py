# Jo adapter for operator_follow (mlisi1/operator_follow): includes operator_tracker's live.launch.py with Jo's topics.
# DRIVES by default (maintainer, 2026-12-14; AGENTS.md rule 10): the gated command goes to the base,
# cmd_vel_out:=/cmd_vel as geometry_msgs/Twist. operator_follow_drive:=false is a dry run (/follow/cmd_vel_gated,
# TwistStamped, nothing listens). The gate (operator_follow 02e362f) publishes zero at 20 Hz whenever it isn't
# FOLLOWING, so it must be the only /cmd_vel publisher: the launch refuses core Nav2 (navigation:=true /
# navigation_gps:=true) and a driving jo_operator in experiment:=; don't run heading_align, demo_circle or teleop
# with it. The base's safe mode still forwards /cmd_vel only after the RC is confirmed (SWB flick, or the SWD flip).
# Not covered: a crash of the gate node (the Bunker driver has no command timeout): SWB down to RC is the kill.
# Needs operator_follow with live.launch.py's color_format argument (raw colour input, 2026-12-11).
import os
import re

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, LogInfo, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource

# Every live.launch.py argument, with Jo's value (docs/reference/topics-frames.md). Colour: Jo publishes only raw
# sensor_msgs/Image (the Crosslab recording of 2026-12-11 has no compressed colour). Depth: the raw aligned depth
# (16UC1 Image). Tracker odometry: GLIM's local odometry (child base_link).
JO = {
    'nav2': 'true',
    'mode': 'standalone',
    'operator_behind': '',
    'speed_max': '0.5',
    'lidar_topic': '/velodyne_points',
    'profile': 'new_stack',
    'footprint': '[[0.49, 0.40], [0.49, -0.40], [-0.62, -0.40], [-0.62, 0.40]]',
    'lidar_min_range': '0.0',          # 1.3 if the flag is mounted (operator_follow_lidar_min_range:=1.3)
    'odom_topic': '/glim_ros/odometry/local',
    'color_format': 'raw',
    'front_color': '/front_camera/camera/color/image_raw',
    'back_color': '/back_camera/camera/color/image_raw',
    'depth_format': 'raw',
    'front_depth': '/front_camera/camera/aligned_depth_to_color/image_raw',
    'back_depth': '/back_camera/camera/aligned_depth_to_color/image_raw',
    'zone_x_min': '1.5', 'zone_x_max': '3.0', 'zone_y_min': '-1.0', 'zone_y_max': '1.0',
    # RC lock (operator_follow a9bc48e): SWD down calls /operator_tracker/lock, up calls release. Off by default
    # (operator_follow_rc_lock:=true). The flip also confirms the RC to the base's safe mode, i.e. it enables /cmd_vel.
    'rc_lock': 'false',
    'rc_switch': 'swd',
    'rc_topic': '/bunker_rc_state',
    'rc_status_topic': '/bunker_status',
}
# The velocity output: set only by operator_follow_drive, never overridable on its own (so the checks below can't be
# bypassed with operator_follow_cmd_vel_out:=/cmd_vel).
DRY_RUN_OUT = {'cmd_vel_out': 'cmd_vel_gated', 'cmd_vel_out_stamped': 'true'}   # -> /follow/cmd_vel_gated
DRIVE_OUT = {'cmd_vel_out': '/cmd_vel', 'cmd_vel_out_stamped': 'false'}          # Jo's base: Twist on /cmd_vel
# Every live.launch.py argument is passed explicitly (JO above, plus wheel_odom_topic and use_sim_time below), so no
# generic bringup argument (mode:=, profile:=, speed_max:=, odom_topic:=, ...) reaches live.launch.py.
# Command-line overrides carry the operator_follow_ prefix (operator_follow_speed_max:=0.3,
# operator_follow_lidar_min_range:=1.3, operator_follow_wheel_odom_topic:=/odometry/local, ...).
OVERRIDABLE = tuple(JO) + ('wheel_odom_topic',)
PREFIX = 'operator_follow_'


def _include(context, *args, **kwargs):
    cfg = context.launch_configurations
    on = lambda k, default='false': cfg.get(k, default).lower() in ('true', '1')
    a = dict(JO)
    # The Nav2 controller needs odometry with velocity: the local EKF publishes /odometry/local in GPS mode and
    # /odometry/filtered in local mode (full_navigation).
    gps = on('localization_gps') or on('navigation_gps')
    a['wheel_odom_topic'] = '/odometry/local' if gps else '/odometry/filtered'
    a['use_sim_time'] = cfg.get('use_sim_time', 'false')
    for k in OVERRIDABLE:
        if PREFIX + k in cfg:
            a[k] = cfg[PREFIX + k]
    drive = on(PREFIX + 'drive', 'true')
    actions = []
    if drive:
        clash = [k + ':=true' for k in ('navigation', 'navigation_gps') if on(k)]
        others = set(re.split(r'[,\s]+', cfg.get('experiment', '')))
        if 'jo_operator' in others and on('jo_operator_drive', 'true'):
            clash.append('experiment jo_operator (driving)')
        if clash:
            raise RuntimeError(f"operator_follow drives /cmd_vel, and so does {', '.join(clash)}: two motion owners. "
                               "Drop the other one, or operator_follow_drive:=false for a dry run.")
        actions.append(LogInfo(msg='[operator_follow] DRIVE: the gated command goes to the base on /cmd_vel (Twist). '
                                   'Keep the RC in hand: SWB down to RC stops it.'))
    else:
        actions.append(LogInfo(msg='[operator_follow] DRY RUN (operator_follow_drive:=false): /follow/cmd_vel_gated'))
    a.update(DRIVE_OUT if drive else DRY_RUN_OUT)
    live = os.path.join(get_package_share_directory('operator_tracker'), 'launch', 'live.launch.py')
    return actions + [IncludeLaunchDescription(PythonLaunchDescriptionSource(live), launch_arguments=a.items())]


def generate_launch_description():
    return LaunchDescription([OpaqueFunction(function=_include)])
