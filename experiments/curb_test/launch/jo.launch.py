# Jo adapter for curb_test (mlisi1/curb_test): includes road_edge_perception's live.launch.py with Jo's topics.
# DRY RUN by design: the guard's checked command goes to /curb_test/cmd_vel (geometry_msgs/Twist), which nothing on
# Jo listens to; live.launch.py refuses /cmd_vel and the other core velocity topics. TF: only odom -> road_map.
# Some live.launch.py arguments can be given on the bringup's command line with a curb_ prefix (curb_costmap:=true).
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource

# Jo's inputs (docs/reference/topics-frames.md). Depth: the unaligned depth's RVL compressedDepth (848x480), never
# the aligned depth's PNG transport (AGENTS.md rule 12). Colour raw: the texture node keeps one image every 0.2 s.
# Mounts, the IMU rotation and the ground height come from TF (rule 13): no corrections here.
JO = {
    'namespace': 'curb_test',
    'imu_topic': '/imu/data',          # roll/pitch only (orientation rotated into base_link with TF); yaw unused
    'front_camera_depth_topic': '/front_camera/camera/depth/image_rect_raw/compressedDepth',
    'front_camera_info_topic': '/front_camera/camera/depth/camera_info',
    'front_camera_transport': 'compressed',
    'back_camera_depth_topic': '/back_camera/camera/depth/image_rect_raw/compressedDepth',
    'back_camera_info_topic': '/back_camera/camera/depth/camera_info',
    'back_camera_transport': 'compressed',
    'depth_max_rate': '10.0',          # per camera [Hz]; the grid publishes at 5 Hz
    'color_topic': '/front_camera/camera/color/image_raw',
    'color_info_topic': '/front_camera/camera/color/camera_info',
    'color_transport': 'raw',
    'lidar_topic': '/velodyne_points',
    'cmd_vel_in': '/cmd_vel',          # the command that reaches the base (subscribed only)
    'cmd_vel_in_stamped': 'false',
    'cmd_vel_out': '/curb_test/cmd_vel',
    'odom_level_roll_deg': '0.0',      # the EKF's odom is level
    'odom_level_pitch_deg': '0.0',
    'cameras': 'front_camera,back_camera',
    'texture': 'true',
    'guard': 'true',
    'guard_mode': 'guard',
    'reference_side': 'right',
    'costmap': 'false',
    'extra_params': '',
}
# Every live.launch.py argument is passed explicitly (JO above, plus odom_topic and use_sim_time below), so no
# generic bringup argument (costmap:=, namespace:=, ...) reaches live.launch.py through the launch configuration.
# Bringup command-line overrides: every bringup argument reaches every active experiment, so ours carry the curb_
# prefix (curb_costmap:=true, curb_depth_max_rate:=15.0, ...) and are mapped here to live.launch.py's names.
OVERRIDABLE = ('depth_max_rate', 'costmap', 'texture', 'guard', 'guard_mode', 'reference_side', 'cameras',
               'cmd_vel_in', 'cmd_vel_in_stamped', 'color_transport', 'odom_topic')


def _include(context, *args, **kwargs):
    cfg = context.launch_configurations
    on = lambda k: cfg.get(k, 'false').lower() in ('true', '1')
    a = dict(JO)
    # x, y, yaw from the local EKF (= TF odom): /odometry/local in GPS mode, /odometry/filtered in local mode.
    gps = on('localization_gps') or on('navigation_gps')
    a['odom_topic'] = '/odometry/local' if gps else '/odometry/filtered'
    a['use_sim_time'] = cfg.get('use_sim_time', 'false')
    for k in OVERRIDABLE:
        if 'curb_' + k in cfg:
            a[k] = cfg['curb_' + k]
    live = os.path.join(get_package_share_directory('road_edge_perception'), 'launch', 'live.launch.py')
    return [IncludeLaunchDescription(PythonLaunchDescriptionSource(live), launch_arguments=a.items())]


def generate_launch_description():
    return LaunchDescription([OpaqueFunction(function=_include)])
