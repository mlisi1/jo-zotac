# Jo adapter for operator_follow (mlisi1/operator_follow): includes operator_tracker's live.launch.py with Jo's topics.
# DRY RUN by design: its only velocity output is /follow/cmd_vel_gated (TwistStamped), which nothing on Jo listens to.
# Needs operator_follow with live.launch.py's color_format argument (raw colour input, 2026-12-11).
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, OpaqueFunction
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
# Every live.launch.py argument is passed explicitly (JO above, plus wheel_odom_topic and use_sim_time below), so no
# generic bringup argument (mode:=, profile:=, speed_max:=, odom_topic:=, ...) reaches live.launch.py.
# Command-line overrides carry the operator_follow_ prefix (operator_follow_speed_max:=0.3,
# operator_follow_lidar_min_range:=1.3, operator_follow_wheel_odom_topic:=/odometry/local, ...).
OVERRIDABLE = tuple(JO) + ('wheel_odom_topic',)
PREFIX = 'operator_follow_'


def _include(context, *args, **kwargs):
    cfg = context.launch_configurations
    on = lambda k: cfg.get(k, 'false').lower() in ('true', '1')
    a = dict(JO)
    # The Nav2 controller needs odometry with velocity: the local EKF publishes /odometry/local in GPS mode and
    # /odometry/filtered in local mode (full_navigation).
    gps = on('localization_gps') or on('navigation_gps')
    a['wheel_odom_topic'] = '/odometry/local' if gps else '/odometry/filtered'
    a['use_sim_time'] = cfg.get('use_sim_time', 'false')
    for k in OVERRIDABLE:
        if PREFIX + k in cfg:
            a[k] = cfg[PREFIX + k]
    live = os.path.join(get_package_share_directory('operator_tracker'), 'launch', 'live.launch.py')
    return [IncludeLaunchDescription(PythonLaunchDescriptionSource(live), launch_arguments=a.items())]


def generate_launch_description():
    return LaunchDescription([OpaqueFunction(function=_include)])
