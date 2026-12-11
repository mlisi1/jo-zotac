# Jo adapter for operator_follow (mlisi1/operator_follow): includes its live launch with Jo's topics.
# DRY RUN by design: its only velocity output is /follow/cmd_vel_gated (TwistStamped), which nothing on Jo listens to.
# Every argument of live.launch.py can be passed on the bringup's command line (speed_max:=, lidar_min_range:=, ...).
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource


def _include(context, *args, **kwargs):
    cfg = context.launch_configurations
    on = lambda k: cfg.get(k, 'false').lower() in ('true', '1')
    extra = {}
    # The Nav2 controller needs odometry with velocity: the local EKF publishes /odometry/local in GPS mode and
    # /odometry/filtered in local mode (full_navigation). An explicit wheel_odom_topic:= wins.
    if 'wheel_odom_topic' not in cfg:
        gps = on('localization_gps') or on('navigation_gps')
        extra['wheel_odom_topic'] = '/odometry/local' if gps else '/odometry/filtered'
    live = os.path.join(get_package_share_directory('operator_tracker'), 'launch', 'live.launch.py')
    return [IncludeLaunchDescription(PythonLaunchDescriptionSource(live), launch_arguments=extra.items())]


def generate_launch_description():
    return LaunchDescription([OpaqueFunction(function=_include)])
