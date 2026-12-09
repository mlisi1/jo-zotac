# Jo adapter for this experiment: what runs on Jo and how (remaps to Jo's topics, frames, parameters).
# Included by jo_bringup with experiment:=<name>. Every launch argument of the bringup is visible here
# (use_sim_time, front_cam, ...). Keep the algorithm's own repo generic: Jo specifics go here.
from launch import LaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    return LaunchDescription([
        Node(
            package='TODO_package',
            executable='TODO_node',
            name='TODO_node',
            output='screen',
            emulate_tty=True,
            parameters=[{'use_sim_time': use_sim_time}],
            # remappings=[('input_cloud', '/velodyne_points')],
        ),
    ])
