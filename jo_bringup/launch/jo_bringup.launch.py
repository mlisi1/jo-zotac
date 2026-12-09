from launch import LaunchDescription
from launch_ros.actions import Node
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import IncludeLaunchDescription, SetEnvironmentVariable, DeclareLaunchArgument, ExecuteProcess, RegisterEventHandler, OpaqueFunction, GroupAction, SetLaunchConfiguration, LogInfo
from ament_index_python.packages import get_package_share_directory, PackageNotFoundError
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch.event_handlers import OnShutdown
import os
import tempfile


def generate_launch_description():

    # ENV VAR
    tty1 = SetEnvironmentVariable('RCUTILS_COLORIZED_OUTPUT', '1')
    tty2 = SetEnvironmentVariable('RCUTILS_LOGGING_USE_STDOUT', '1')
    tty3 = SetEnvironmentVariable('RCUTILS_LOGGING_BUFFERED_STREAM', '0')


    # NODE LAUNCH PARAMS
    launch_imu_arg = DeclareLaunchArgument(
        'imu',
        default_value='true',
        description='Whether to launch the IMU stack'
    )

    launch_gnss_arg = DeclareLaunchArgument(
        'gnss',
        default_value='false',
        description='Whether to launch the GNSS stack (needs imu:=true)'
    )

    # RViz: one instance, owned by this file (the included navigation launches get rviz:=false).
    # The aliases pass rviz_config, so appending rviz:=true opens the view that fits the alias.
    launch_rviz_arg = DeclareLaunchArgument(
        'rviz',
        default_value='false',
        description='Launch RViz with rviz_config'
    )

    rviz_config_arg = DeclareLaunchArgument(
        'rviz_config',
        default_value='',
        description='RViz view: sensors, navigation, gps_navigation (jo_bringup/rviz/<name>.rviz) or a '
                    '.rviz path. Empty: picked from the stacks launched (navigation_gps/localization_gps '
                    '-> gps_navigation, navigation/localization -> navigation, else sensors)'
    )

    launch_lidar_arg = DeclareLaunchArgument(
        'lidar',
        default_value='true',
        description='Whether to launch the Velodyne stack'
    )

    launch_front_cam_arg = DeclareLaunchArgument(
        'front_cam',
        default_value='false',
        description='Whether to launch the RealSense front camera stack'
    )

    launch_back_cam_arg = DeclareLaunchArgument(
        'back_cam',
        default_value='false',
        description='Whether to launch the RealSense back camera stack'
    )

    bunker_safe_mode_arg = DeclareLaunchArgument(
        'bunker_safe_mode',
        default_value='true',
        description='Bunker: forward /cmd_vel only while the RC transmitter is connected (bunker_base safe_mode)'
    )

    launch_bunker_arg = DeclareLaunchArgument(
        'bunker',
        default_value='false',
        description='Whether to launch the Agilex Bunker interface'
    )

    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value='false',
        description='Whether to use simulation time'
    )

    launch_localization_arg = DeclareLaunchArgument(
        'localization',
        default_value='false',
        description='Whether to launch the localization stack'
    )

    # Forwarded to the localization launch files (included launches inherit it)
    launch_glim_view_arg = DeclareLaunchArgument(
        'glim_view',
        default_value='false',
        description='Whether to open the GLIM viewer window (needs a display; GLIM dies if it is lost)'
    )

    launch_localization_gps_arg = DeclareLaunchArgument(
        'localization_gps',
        default_value='false',
        description='Whether to launch the GPS-based localization stack'
    )


    launch_navigation_arg = DeclareLaunchArgument(
        'navigation',
        default_value='false',
        description='Whether to launch the navigation stack'
    )

    launch_navigation_gps_arg = DeclareLaunchArgument(
        'navigation_gps',
        default_value='false',
        description='Whether to launch the GPS-based navigation stack'
    )
   


    # Experiments (docs/stack/experiments.md): names of experiments/<name>/, built at container start from
    # $JO_EXPERIMENTS. Each one's Jo adapter launch is included; an unknown or broken one aborts the launch.
    experiment_arg = DeclareLaunchArgument(
        'experiment',
        default_value='',
        description='Experiments to launch, comma-separated (experiments/<name>/, must be in $JO_EXPERIMENTS; '
                    '`jo_exp list`)'
    )

    # PKGS
    imu_pkg = get_package_share_directory('xsens_mti_ros2_driver')
    navigation_pkg = get_package_share_directory('jo_navigation')
    velodyne_pkg = get_package_share_directory('velodyne')
    gnss_pkg = get_package_share_directory('ntrip')
    description_pkg = get_package_share_directory('jo_description')
    self_pkg = get_package_share_directory('jo_bringup')
    bunker_pkg = get_package_share_directory('bunker_base')

    #SCRIPTS
    can_up = os.path.join(self_pkg, 'utils', 'can_up.sh')
    can_down  = os.path.join(self_pkg, 'utils', 'can_down.sh')


    # LAUNCH FILES
    imu_launch = os.path.join(imu_pkg, 'launch', 'xsens_mti_node.launch.py')
    velodyne_launch = os.path.join(velodyne_pkg, 'launch', 'velodyne-all-nodes-VLP16-launch.py')
    gnss_launch = os.path.join(gnss_pkg, 'launch', 'ntrip_launch.py')
    description_launch = os.path.join(description_pkg, 'launch', 'description.launch.py')
    bunker_launch = os.path.join(bunker_pkg, 'launch', 'bunker_base.launch.py')
    localization_launch = os.path.join(navigation_pkg, 'launch', 'localization.launch.py')
    localization_gps_launch = os.path.join(navigation_pkg, 'launch', 'localization_gps.launch.py')
    navigation_launch = os.path.join(navigation_pkg, 'launch', 'navigation_local.launch.py')
    navigation_gps_launch = os.path.join(navigation_pkg, 'launch', 'navigation_gps.launch.py')




    # CONFIG PATHS
    imu_param = os.path.join(self_pkg, 'config', 'imu', 'xsens_mti_node.yaml')
    gnss_param = os.path.join(self_pkg, 'config', 'imu', 'ntrip-param.yaml')
    front_cam_config = os.path.join(self_pkg, 'config', 'cameras', 'front_d455.yaml')
    back_cam_config = os.path.join(self_pkg, 'config', 'cameras', 'back_d455.yaml')



    # CONFIG PATH PARAMS
    imu_param_file_arg = DeclareLaunchArgument(
        'imu_param',
        default_value=imu_param,
        description='IMU param file passed to imu launch'
    )

    gnss_param_file_arg = DeclareLaunchArgument(
        'gnss_param',
        default_value=gnss_param,
        description='GNSS param file passed to ntrip launch'
    )
    


    # INCLUDED LAUNCH FILES

    ## Robot description
    description = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(description_launch),          
    )

    ## IMU
    imu = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(imu_launch),          
        launch_arguments={
            'param_file': LaunchConfiguration('imu_param'),
        }.items(),
        condition=IfCondition(LaunchConfiguration('imu'))
    )

    ## GNSS
    def resolve_ntrip_params(context, *args, **kwargs):
        # Substitutes ${NTRIP_USERNAME}/${NTRIP_PASSWORD} placeholders in the
        # gnss_param yaml with values from the environment (see .env / compose.yaml
        # env_file), so real NTRIP credentials never need to be committed to git.
        template_path = LaunchConfiguration('gnss_param').perform(context)
        with open(template_path) as f:
            content = f.read()

        content = content.replace('${NTRIP_USERNAME}', os.environ.get('NTRIP_USERNAME', ''))
        content = content.replace('${NTRIP_PASSWORD}', os.environ.get('NTRIP_PASSWORD', ''))

        fd, resolved_path = tempfile.mkstemp(suffix='.yaml', prefix='ntrip-param-')
        with os.fdopen(fd, 'w') as f:
            f.write(content)

        context.launch_configurations['gnss_param'] = resolved_path
        return []

    resolve_ntrip_params_action = OpaqueFunction(
        function=resolve_ntrip_params,
        condition=IfCondition(LaunchConfiguration('gnss')),
    )

    gnss = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gnss_launch),          
        launch_arguments={
            'param_file': LaunchConfiguration('gnss_param'),
            'log_level': 'error',
        }.items(),
        condition=IfCondition(LaunchConfiguration('gnss'))
    )

    ## Velodyne
    velodyne = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(velodyne_launch),          
        condition=IfCondition(LaunchConfiguration('lidar'))
    )   

    ## Bunker interface
    bunker_condition = IfCondition(LaunchConfiguration('bunker'))

    bunker = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(bunker_launch),   
        launch_arguments={
            # /odom in odom -> base_link, no TF: the EKF owns odom -> base_link (mlisi1/bunker_ros2 dev)
            'publish_tf': 'false',
            'safe_mode': LaunchConfiguration('bunker_safe_mode'),
        }.items(),       
        condition=bunker_condition
    )

    can_up_action = ExecuteProcess(
        cmd=['bash', can_up],
        output='screen',
        condition=bunker_condition,
    )

    def _run_can_down(context, *args, **kwargs):
        # Run command directly via subprocess; avoids ExecuteProcess re-execution issues
        import subprocess
        subprocess.run(['bash', can_down], check=False)
        return []

    can_down_on_shutdown = RegisterEventHandler(
        OnShutdown(on_shutdown=[
            OpaqueFunction(function=_run_can_down),
        ]),
        condition=bunker_condition,
    )



    localization = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(localization_launch),          
        condition=IfCondition(LaunchConfiguration('localization'))
    )  

    localization_gps = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(localization_gps_launch),          
        condition=IfCondition(LaunchConfiguration('localization_gps'))
    )  


    # Scoped rviz:=false: this file runs the only RViz
    navigation = GroupAction(
        scoped=True,
        condition=IfCondition(LaunchConfiguration('navigation')),
        actions=[
            SetLaunchConfiguration('rviz', 'false'),
            IncludeLaunchDescription(PythonLaunchDescriptionSource(navigation_launch)),
        ],
    )

    # Scoped rviz:=false: this file runs the only RViz
    navigation_gps = GroupAction(
        scoped=True,
        condition=IfCondition(LaunchConfiguration('navigation_gps')),
        actions=[
            SetLaunchConfiguration('rviz', 'false'),
            IncludeLaunchDescription(PythonLaunchDescriptionSource(navigation_gps_launch)),
        ],
    )




    ## Experiments. The package name is written literally on purpose: DendROS finds the included packages
    ## by parsing this file, and merges the generated jo_experiments config (the experiments' log groups).
    def include_experiments(context, *args, **kwargs):
        if not LaunchConfiguration('experiment').perform(context).strip():
            return []
        try:
            exp_pkg = get_package_share_directory('jo_experiments')
        except PackageNotFoundError:
            raise RuntimeError('experiment:= given, but the jo_experiments overlay is not built/sourced: '
                               'restart the container (its entrypoint builds it) or run `jo_exp build`')
        return [IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(exp_pkg, 'launch', 'experiments.launch.py')))]

    experiments = OpaqueFunction(function=include_experiments)


    # NODES 

    def rviz_node(context, *args, **kwargs):
        def on(name):
            return LaunchConfiguration(name).perform(context).lower() in ('true', '1')
        view = LaunchConfiguration('rviz_config').perform(context).strip()
        if not view:
            if on('navigation_gps') or on('localization_gps'):
                view = 'gps_navigation'
            elif on('navigation') or on('localization'):
                view = 'navigation'
            else:
                view = 'sensors'
        path = view if view.endswith('.rviz') else os.path.join(self_pkg, 'rviz', view + '.rviz')
        if not os.path.isfile(path):
            raise RuntimeError(f"rviz_config '{view}': {path} not found "
                               f"(views: {sorted(f[:-5] for f in os.listdir(os.path.join(self_pkg, 'rviz')))})")
        return [
            LogInfo(msg=f'[jo_bringup] RViz view: {path}'),
            Node(
                package='rviz2',
                executable='rviz2',
                arguments=['-d', path],
                output='screen',
                emulate_tty=True,
                parameters=[{'use_sim_time': on('use_sim_time')}],
            ),
        ]

    rviz = OpaqueFunction(function=rviz_node, condition=IfCondition(LaunchConfiguration('rviz')))
    
    front_cam = Node(
        package='realsense2_camera',
        executable='realsense2_camera_node',
        namespace='front_camera',
        output='screen',
        parameters=[front_cam_config],
        condition=IfCondition(LaunchConfiguration('front_cam')),
    )

    back_cam = Node(
        package='realsense2_camera',
        executable='realsense2_camera_node',
        namespace='back_camera',
        output='screen',
        parameters=[back_cam_config],
        condition=IfCondition(LaunchConfiguration('back_cam')),
    )

    
    return LaunchDescription([
        tty1,
        tty2,
        tty3,
        launch_imu_arg,
        launch_lidar_arg,
        launch_gnss_arg,
        launch_rviz_arg,
        rviz_config_arg,
        launch_front_cam_arg,
        launch_back_cam_arg,
        launch_bunker_arg,
        bunker_safe_mode_arg,
        launch_localization_arg,
        launch_localization_gps_arg,
        launch_glim_view_arg,
        launch_navigation_arg,
        launch_navigation_gps_arg,
        imu_param_file_arg,  
        gnss_param_file_arg,  
        use_sim_time_arg,
        experiment_arg,
        description,
        imu,
        resolve_ntrip_params_action,
        gnss,
        bunker,
        localization,
        localization_gps,
        navigation,
        navigation_gps,
        velodyne,
        rviz,
        front_cam,
        back_cam,
        experiments,
        can_up_action,
        can_down_on_shutdown
    ])
